"""Распознавание текущих денег персонажа из HUD GTA5RP."""
from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class BalanceSnapshot:
    cash: float | None = None
    bank: float | None = None

    @property
    def total(self) -> float | None:
        values = [value for value in (self.cash, self.bank) if value is not None]
        return sum(values) if values else None


class BalanceParser:
    AMOUNT = re.compile(r"(?:\$\s*)?(\d(?:[\s.,'’]*\d){0,14})\s*(?:\$|s|₽)?", re.I)

    @staticmethod
    def _number(raw: str) -> float | None:
        digits = re.sub(r"\D", "", raw)
        if not digits:
            return None
        value = float(digits)
        return value if 0 < value <= 10_000_000_000 else None

    def parse(self, text: str) -> BalanceSnapshot:
        cash = None
        bank = None
        unlabeled: list[float] = []

        for raw_line in text.splitlines():
            line = " ".join(raw_line.split())
            lowered = line.lower()
            amounts = [self._number(match.group(1)) for match in self.AMOUNT.finditer(line)]
            amounts = [value for value in amounts if value is not None]
            if not amounts:
                continue
            value = max(amounts)
            if any(word in lowered for word in ("налич", "cash", "кошел", "руках")):
                cash = value
            elif any(word in lowered for word in ("банк", "bank", "карта", "счёт", "счет")):
                bank = value
            else:
                unlabeled.append(value)

        # В HUD GTA5RP подписи показаны иконками. На реальном интерфейсе
        # верхняя строка — банковская карта, нижняя зелёная строка — наличные.
        unique: list[float] = []
        for value in unlabeled:
            if value not in unique:
                unique.append(value)
        if bank is None and unique:
            bank = unique[0]
        if cash is None and len(unique) > 1:
            cash = unique[1]
        elif cash is None and unique and bank is not None:
            # Если OCR увидел только одну строку, не угадываем вторую.
            cash = None
        return BalanceSnapshot(cash=cash, bank=bank)
