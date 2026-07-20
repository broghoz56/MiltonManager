"""Связка зон интерфейса, OCR, парсера и записи операций."""
from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from src.scanner.money_parser import MoneyEvent, MoneyParser
from src.scanner.balance_parser import BalanceParser, BalanceSnapshot
from src.scanner.notification_regions import (
    DEFAULT_REGIONS, BALANCE_REGIONS, BANK_REGION, OPERATIONS_REGION
)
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
    def __init__(self, database, logger, duplicate_ttl: int = 25, debug_dir="captures"):
        self.database = database
        self.logger = logger
        self.ocr = OCREngine()
        self.parser = MoneyParser()
        self.balance_parser = BalanceParser()
        self.last_balance_candidate = None
        self.balance_confirmations = 0
        self.last_save_error = ""
        self.duplicate_ttl = duplicate_ttl
        self.recent_events: dict[str, float] = {}
        self.region_signatures: dict[str, np.ndarray] = {}
        self.change_threshold = 3.0
        self.process_count = 0
        self.last_balance_scan = 0.0
        self.balance_scan_interval = 2.0
        self.force_ocr_every = 4
        self.debug_dir = Path(debug_dir)
        self.debug_dir.mkdir(parents=True, exist_ok=True)

    @property
    def available(self) -> bool:
        return self.ocr.available

    def _event_key(self, event: MoneyEvent) -> str:
        payload = (
            f"{event.transaction_type}|{event.amount:.2f}|{event.category}"
        )
        return hashlib.sha1(payload.encode("utf-8")).hexdigest()

    def _is_duplicate(self, event: MoneyEvent, now: float) -> bool:
        expired = [k for k, ts in self.recent_events.items() if now - ts > self.duplicate_ttl]
        for key in expired:
            self.recent_events.pop(key, None)
        return self._event_key(event) in self.recent_events

    def _remember_event(self, event: MoneyEvent, now: float) -> None:
        self.recent_events[self._event_key(event)] = now

    @staticmethod
    def _signature(image) -> np.ndarray:
        gray = cv2.cvtColor(np.array(image.convert("RGB")), cv2.COLOR_RGB2GRAY)
        return cv2.resize(gray, (48, 24), interpolation=cv2.INTER_AREA)

    def _region_changed(self, name: str, image) -> bool:
        current = self._signature(image)
        previous = self.region_signatures.get(name)
        self.region_signatures[name] = current
        if previous is None:
            return True
        difference = float(np.mean(cv2.absdiff(current, previous)))
        return difference >= self.change_threshold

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
                )
                if not transaction_id:
                    raise RuntimeError("SQLite не вернула ID добавленной операции")
                self._remember_event(event, now)
                saved += 1
            except Exception as error:
                self.last_save_error = str(error)
                self.logger.error(f"OCR не смог записать операцию в БД: {error}")
                continue
            sign = {"income": "+", "expense": "-", "transfer": "⇄"}.get(
                event.transaction_type, "•"
            )
            self.logger.info(
                f"OCR добавил операцию: {sign}{event.amount:.0f}, "
                f"{event.category}, {event.source_text}"
            )
        return saved

    def _save_debug_crop(self, region_name: str, crop) -> str:
        path = self.debug_dir / f"{region_name}.png"
        try:
            crop.save(path, format="PNG")
            return str(path)
        except OSError as error:
            self.logger.error(f"Не удалось сохранить область OCR {region_name}: {error}")
            return ""


    def has_money_signal(self, image) -> bool:
        """Быстрая проверка полного кадра без запуска Tesseract."""
        return (
            self.ocr.has_bank_signal(BANK_REGION.crop(image))
            or self.ocr.has_operations_signal(OPERATIONS_REGION.crop(image))
        )

    def _read_balance(self, image) -> BalanceSnapshot | None:
        texts = []
        for region in BALANCE_REGIONS:
            crop = region.crop(image)
            self._save_debug_crop(region.name, crop)
            text = self.ocr.read_balance_region(crop)
            if text:
                texts.append(text)
        if not texts:
            self.logger.warning(f"OCR баланса: текст не распознан. {self.ocr.last_error or ''}")
            return None
        raw_text = "\n".join(texts)
        snapshot = self.balance_parser.parse(raw_text)
        self.logger.info(f"OCR баланса: {raw_text.replace(chr(10), ' | ')}")
        # Не сохраняем частичное или явно ошибочное чтение.
        if snapshot.cash is None or snapshot.bank is None:
            self.logger.warning(f"OCR баланса дал неполный результат: cash={snapshot.cash}, bank={snapshot.bank}")
            return None
        if not (0 < snapshot.cash <= 10_000_000_000 and 0 < snapshot.bank <= 10_000_000_000):
            return None

        # Защита от типичной ошибки игрового OCR: выпадение последнего нуля.
        # Например, постоянные 4000 наличных один режим может прочитать как 400.
        # Не даём одиночному ошибочному кадру перезаписать уже подтверждённый
        # баланс, если новое значение отличается ровно в 10 раз.
        previous = self.database.get_player_balance() or {}
        previous_cash = previous.get("cash")
        previous_bank = previous.get("bank")
        cash = snapshot.cash
        bank = snapshot.bank
        if previous_cash and (cash * 10 == previous_cash or previous_cash * 10 == cash):
            self.logger.warning(
                f"OCR наличных дал подозрительное значение {cash:.0f}; "
                f"сохраняю подтверждённое {previous_cash:.0f}"
            )
            cash = float(previous_cash)
        if previous_bank and (bank * 10 == previous_bank or previous_bank * 10 == bank):
            self.logger.warning(
                f"OCR карты дал подозрительное значение {bank:.0f}; "
                f"сохраняю подтверждённое {previous_bank:.0f}"
            )
            bank = float(previous_bank)
        snapshot = BalanceSnapshot(cash=cash, bank=bank)
        self.database.save_player_balance(snapshot.cash, snapshot.bank)
        self.logger.info(f"Баланс сохранён в БД: карта={snapshot.bank:.0f}, наличные={snapshot.cash:.0f}")
        self.last_balance_candidate = (snapshot.cash, snapshot.bank)
        self.balance_confirmations = 1
        return snapshot

    def process(self, image, force: bool = False) -> ScanResult:
        """Обрабатывает полный кадр GTA5RP без пропуска коротких уведомлений.

        Главная ошибка старой версии: Tesseract запускался на каждом пустом кадре
        и занимал 6–12 секунд. Пока он был занят, новые уведомления отбрасывались.
        Теперь сначала выполняется быстрая цветовая проверка (миллисекунды), а OCR
        запускается только когда в зоне действительно появился денежный значок.
        """
        self.process_count += 1
        region_results: list[RegionResult] = []
        for region in DEFAULT_REGIONS:
            region_results.append(RegionResult(
                name=region.name, label=region.label, text='', changed=True,
                saved_count=0, image_path=''
            ))

        bank_crop = BANK_REGION.crop(image)
        operations_crop = OPERATIONS_REGION.crop(image)

        bank_signal = self.ocr.has_bank_signal(bank_crop)
        operations_signal = self.ocr.has_operations_signal(operations_crop)

        bank_text = self.ocr.read_bank_crop(bank_crop) if bank_signal else ''
        operations_text = self.ocr.read_operations_crop(operations_crop) if operations_signal else ''

        bank_raw = self.parser.parse(bank_text) if bank_text else []
        bank_events = [
            event for event in self.parser.collapse_bank_transfers(bank_raw)
            if event.transaction_type == 'transfer'
        ]
        operation_events = self.parser.parse(operations_text) if operations_text else []
        operation_events = [
            event for event in operation_events
            if event.transaction_type in ('income', 'expense')
        ]

        events: list[MoneyEvent] = []
        seen: set[tuple[str, float, str]] = set()
        for event in bank_events + operation_events:
            key = (event.transaction_type, event.amount, event.category)
            if key not in seen:
                seen.add(key)
                events.append(event)

        total_saved = self._save_events(events) if events else 0

        # Баланс читаем редко либо сразу после денежного события. Так постоянный
        # HUD не блокирует распознавание коротких уведомлений.
        now = time.monotonic()
        balance_due = force or (now - self.last_balance_scan >= self.balance_scan_interval)
        balance = None
        if balance_due:
            # HUD баланса находится в отдельной зоне и читается независимо от
            # всплывающего дохода/расхода. Раньше наличие -300$ блокировало
            # чтение карты и наличных до исчезновения уведомления.
            self.last_balance_scan = now
            balance = self._read_balance(image)
        if events:
            # После события обновляем HUD на первом свободном кадре.
            self.last_balance_scan = 0.0

        parts = []
        if bank_text:
            parts.append(f"Банк OCR: {bank_text.replace(chr(10), ' | ')}")
        if operations_text:
            parts.append(f"Операции OCR: {operations_text.replace(chr(10), ' | ')}")

        if parts:
            diagnostic = '; '.join(parts) + f"; событий: {len(events)}; записано: {total_saved}."
            if self.last_save_error:
                diagnostic += f" Ошибка БД: {self.last_save_error}"
        elif bank_signal or operations_signal:
            diagnostic = 'Денежный значок найден, но OCR не смог прочитать сумму.'
        else:
            diagnostic = 'Кадр проверен за миллисекунды. Денежных уведомлений сейчас нет.'

        if balance is not None:
            diagnostic += (
                f" Баланс распознан: карта {balance.bank:.0f}$, "
                f"наличные {balance.cash:.0f}$."
            )
        elif balance_due:
            diagnostic += ' Баланс HUD пока не распознан; сохранён снимок player_balance.png.'

        combined_text = '\n'.join(text for text in (bank_text, operations_text) if text)
        return ScanResult(
            text=combined_text, events=events, saved_count=total_saved,
            regions=region_results, diagnostic_text=diagnostic, balance=balance
        )
