"""Milton Scanner v2: баланс HUD -> подтверждение -> операции в SQLite."""
from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass
from pathlib import Path

from src.scanner.balance_parser import BalanceSnapshot
from src.scanner.money_parser import MoneyEvent
from src.scanner.notification_regions import BALANCE_REGION
from src.scanner.ocr_engine import OCREngine


@dataclass
class RegionResult:
    name: str
    label: str
    text: str
    changed: bool
    saved_count: int
    image_path: str = ""


@dataclass
class ScanResult:
    text: str
    events: list[MoneyEvent]
    saved_count: int
    regions: list[RegionResult]
    diagnostic_text: str = ""
    balance: BalanceSnapshot | None = None


class ScannerEngine:
    """Быстрый сканер без Tesseract и языковых файлов."""

    def __init__(self, database, logger, duplicate_ttl: int = 25, debug_dir="captures"):
        self.database = database
        self.logger = logger
        self.ocr = OCREngine()
        self.debug_dir = Path(debug_dir)
        self.debug_dir.mkdir(parents=True, exist_ok=True)

        self.balance_scan_interval = 0.75
        self.last_balance_scan = 0.0
        self.candidate: tuple[int, int] | None = None  # cash, bank
        self.candidate_hits = 0
        self.required_confirmations = 2
        self.confirmed: tuple[int, int] | None = None

        self.duplicate_ttl = duplicate_ttl
        self.recent_events: dict[str, float] = {}
        self.last_save_error = ""

    @property
    def available(self) -> bool:
        return self.ocr.available

    @staticmethod
    def _event_key(event: MoneyEvent) -> str:
        payload = f"{event.transaction_type}|{event.amount:.2f}|{event.category}|{event.description}"
        return hashlib.sha1(payload.encode("utf-8")).hexdigest()

    def _is_duplicate(self, event: MoneyEvent, now: float) -> bool:
        expired = [key for key, timestamp in self.recent_events.items()
                   if now - timestamp > self.duplicate_ttl]
        for key in expired:
            self.recent_events.pop(key, None)
        return self._event_key(event) in self.recent_events

    def _save_events(self, events: list[MoneyEvent]) -> int:
        now = time.monotonic()
        saved = 0
        self.last_save_error = ""
        for event in events:
            if self._is_duplicate(event, now):
                continue
            try:
                transaction_id = self.database.add_transaction(
                    category=event.category,
                    transaction_type=event.transaction_type,
                    amount=event.amount,
                    description=event.description,
                    source="auto",
                )
                if not transaction_id:
                    raise RuntimeError("SQLite не вернула ID операции")
                self.recent_events[self._event_key(event)] = now
                saved += 1
                sign = {"income": "+", "expense": "-", "transfer": "⇄"}.get(
                    event.transaction_type, "•"
                )
                self.logger.info(
                    f"Scanner v2 добавил операцию: {sign}{event.amount:.0f}$ • "
                    f"{event.description}"
                )
            except Exception as error:
                self.last_save_error = str(error)
                self.logger.error(f"Scanner v2 не смог записать операцию: {error}")
        return saved

    def _save_failed_crop(self, crop) -> str:
        path = self.debug_dir / "player_balance_failed.png"
        try:
            crop.save(path, format="PNG")
            return str(path)
        except OSError as error:
            self.logger.error(f"Не удалось сохранить диагностический кадр: {error}")
            return ""

    @staticmethod
    def _safe_delta(old: int, new: int) -> int | None:
        delta = new - old
        if delta == 0:
            return 0
        if abs(delta) > 1_000_000_000:
            return None
        # Защита от типичной ошибки выпадения/добавления нуля.
        if old > 0 and (new == old * 10 or old == new * 10):
            return None
        return delta

    def _events_from_change(
        self,
        old_cash: int,
        old_bank: int,
        new_cash: int,
        new_bank: int,
    ) -> list[MoneyEvent]:
        cash_delta = self._safe_delta(old_cash, new_cash)
        bank_delta = self._safe_delta(old_bank, new_bank)
        if cash_delta is None or bank_delta is None:
            self.logger.warning(
                "Scanner v2 отклонил подозрительное изменение баланса: "
                f"наличные {old_cash}->{new_cash}, карта {old_bank}->{new_bank}"
            )
            return []

        if cash_delta == 0 and bank_delta == 0:
            return []

        # Перемещение одной суммы между наличными и картой — не доход и не расход.
        if cash_delta and bank_delta and cash_delta == -bank_delta:
            direction = (
                "наличные → карта" if cash_delta < 0 else "карта → наличные"
            )
            amount = abs(cash_delta)
            return [MoneyEvent(
                transaction_type="transfer",
                amount=float(amount),
                category="Банк",
                description=f"Авто Scanner v2: перевод {direction}",
                source_text=(
                    f"cash {old_cash}->{new_cash}; bank {old_bank}->{new_bank}"
                ),
            )]

        events: list[MoneyEvent] = []
        for account, delta in (("наличные", cash_delta), ("карта", bank_delta)):
            if not delta:
                continue
            transaction_type = "income" if delta > 0 else "expense"
            amount = abs(delta)
            events.append(MoneyEvent(
                transaction_type=transaction_type,
                amount=float(amount),
                category="Другое",
                description=(
                    f"Авто Scanner v2: изменение счёта «{account}» "
                    f"({'доход' if delta > 0 else 'расход'})"
                ),
                source_text=f"{account}: {delta:+d}$",
            ))
        return events

    def has_money_signal(self, _image) -> bool:
        # Распознавание шаблонов занимает миллисекунды, приоритетный кадр не нужен.
        return False

    def _result_without_scan(self) -> ScanResult:
        return ScanResult(
            text="",
            events=[],
            saved_count=0,
            regions=[],
            diagnostic_text="Scanner v2 ожидает следующий контрольный кадр.",
            balance=None,
        )

    def process(self, image, force: bool = False) -> ScanResult:
        now = time.monotonic()
        if not force and now - self.last_balance_scan < self.balance_scan_interval:
            return self._result_without_scan()
        self.last_balance_scan = now

        crop = BALANCE_REGION.crop(image)
        read = self.ocr.read_balance(crop)
        if read.cash is None or read.bank is None:
            failed_path = self._save_failed_crop(crop)
            diagnostic = (
                f"Scanner v2 не подтвердил баланс: {self.ocr.last_error}."
            )
            if failed_path:
                diagnostic += f" Диагностика: {failed_path}."
            return ScanResult(
                text="",
                events=[],
                saved_count=0,
                regions=[RegionResult(
                    name="player_balance",
                    label="Баланс персонажа",
                    text="",
                    changed=False,
                    saved_count=0,
                    image_path=failed_path,
                )],
                diagnostic_text=diagnostic,
                balance=None,
            )

        current = (int(read.cash), int(read.bank))
        if current != self.candidate:
            self.candidate = current
            self.candidate_hits = 1
        else:
            self.candidate_hits += 1

        text = f"Карта: {current[1]:,}$\nНаличные: {current[0]:,}$".replace(",", " ")
        snapshot = BalanceSnapshot(cash=float(current[0]), bank=float(current[1]))

        if self.candidate_hits < self.required_confirmations:
            return ScanResult(
                text=text,
                events=[],
                saved_count=0,
                regions=[],
                diagnostic_text=(
                    f"Scanner v2 увидел баланс с точностью {read.confidence:.2f}; "
                    f"подтверждение {self.candidate_hits}/{self.required_confirmations}."
                ),
                balance=None,
            )

        events: list[MoneyEvent] = []
        saved_count = 0

        if self.confirmed is None:
            # Первый подтверждённый кадр — только исходная точка, не операция.
            self.confirmed = current
            self.database.save_player_balance(cash=current[0], bank=current[1])
            self.logger.info(
                f"Scanner v2 установил начальный баланс: "
                f"карта={current[1]}, наличные={current[0]}"
            )
            diagnostic = (
                f"Scanner v2 активен. Начальный баланс подтверждён с точностью "
                f"{read.confidence:.2f}."
            )
        elif current != self.confirmed:
            old_cash, old_bank = self.confirmed
            events = self._events_from_change(
                old_cash=old_cash,
                old_bank=old_bank,
                new_cash=current[0],
                new_bank=current[1],
            )

            # Если изменение было отклонено защитой, старый баланс не затираем.
            cash_changed = current[0] != old_cash
            bank_changed = current[1] != old_bank
            if (cash_changed or bank_changed) and not events:
                return ScanResult(
                    text=text,
                    events=[],
                    saved_count=0,
                    regions=[],
                    diagnostic_text=(
                        "Scanner v2 отклонил подозрительное изменение и сохранил "
                        "предыдущий подтверждённый баланс."
                    ),
                    balance=BalanceSnapshot(
                        cash=float(old_cash), bank=float(old_bank)
                    ),
                )

            self.confirmed = current
            self.database.save_player_balance(cash=current[0], bank=current[1])
            saved_count = self._save_events(events)
            diagnostic = (
                f"Scanner v2 обновил баланс; найдено операций: {len(events)}, "
                f"записано: {saved_count}."
            )
            if self.last_save_error:
                diagnostic += f" Ошибка БД: {self.last_save_error}."
        else:
            # Значение не изменилось; обновление timestamp не требуется.
            diagnostic = (
                f"Scanner v2 читает баланс стабильно • точность {read.confidence:.2f}."
            )

        return ScanResult(
            text=text,
            events=events,
            saved_count=saved_count,
            regions=[RegionResult(
                name="player_balance",
                label="Баланс персонажа",
                text=text,
                changed=bool(events),
                saved_count=saved_count,
            )],
            diagnostic_text=diagnostic,
            balance=snapshot,
        )
