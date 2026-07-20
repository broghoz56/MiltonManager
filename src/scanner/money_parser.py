"""Разбор денежных уведомлений GTA5RP."""
from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class MoneyEvent:
    transaction_type: str
    amount: float
    category: str
    description: str
    source_text: str


class MoneyParser:
    INCOME_WORDS = (
        "получ", "заработ", "доход", "продан", "продал", "продажа",
        "награ", "зарплат", "выплат", "прибыл", "преми", "перевод от",
        "пополнил", "пополнение", "зачислен",
    )
    EXPENSE_WORDS = (
        "потрач", "списан", "оплат", "купил", "куплен", "покупка",
        "расход", "штраф", "заправ", "комисси", "перевод игроку",
        "снял", "снятие",
    )

    # Разрешаем пробелы между цифрами и частые OCR-подмены символа $.
    AMOUNT_PATTERN = re.compile(
        r"(?P<sign>[+\-−—–]?)\s*(?:\$|s)?\s*"
        r"(?P<amount>\d(?:[\s.,'’]*\d){0,14})\s*"
        r"(?:\$|s|₽|руб(?:лей|ля)?|доллар(?:ов|а)?)?",
        re.IGNORECASE,
    )

    @staticmethod
    def _clean_amount(raw: str) -> float | None:
        digits = re.sub(r"\D", "", raw)
        if not digits:
            return None
        value = float(digits)
        if value <= 0 or value > 10_000_000_000:
            return None
        return value

    @staticmethod
    def _normalize_line(line: str) -> str:
        return (
            " ".join(line.split())
            .replace("−", "-")
            .replace("—", "-")
            .replace("–", "-")
        )

    @staticmethod
    def _category(text: str) -> str:
        lowered = text.lower()
        if any(word in lowered for word in ("рыб", "улов", "удоч", "нажив")):
            return "Рыбалка"
        if any(word in lowered for word in ("рейс", "дальноб", "груз", "топлив", "заправ")):
            return "Дальнобой"
        if any(word in lowered for word in ("аукцион", "предмет", "перекуп", "рынок")):
            return "Перекуп"
        if any(word in lowered for word in ("банк", "счёт", "счет", "кассир", "перевод")):
            return "Банк"
        return "Другое"

    @staticmethod
    def collapse_bank_transfers(events: list[MoneyEvent]) -> list[MoneyEvent]:
        """Сворачивает одинаковые +/− суммы в перевод наличных на банковский счёт."""
        incomes: dict[float, list[int]] = {}
        expenses: dict[float, list[int]] = {}
        for index, event in enumerate(events):
            target = incomes if event.transaction_type == "income" else expenses
            target.setdefault(event.amount, []).append(index)

        consumed: set[int] = set()
        result: list[MoneyEvent] = []
        for amount in sorted(set(incomes) & set(expenses)):
            pair_count = min(len(incomes[amount]), len(expenses[amount]))
            for pair_index in range(pair_count):
                income_index = incomes[amount][pair_index]
                expense_index = expenses[amount][pair_index]
                consumed.update((income_index, expense_index))
                result.append(
                    MoneyEvent(
                        transaction_type="transfer",
                        amount=amount,
                        category="Банк",
                        description="Авто OCR: Пополнение банковского счёта",
                        source_text=f"Перевод наличных на карту: {amount:.0f}$",
                    )
                )

        result.extend(event for index, event in enumerate(events) if index not in consumed)
        return result

    def parse(self, text: str) -> list[MoneyEvent]:
        """Разбирает денежные строки, включая потерянный OCR-знак.

        Tesseract нередко читает ``10 000$`` без маленького ``+``. Такие
        суммы временно сохраняются как неподписанные. Если в том же кадре
        встречается такая же сумма с противоположным знаком, недостающий знак
        восстанавливается — это типичный банковский перевод GTA5RP.
        """
        events: list[MoneyEvent] = []
        unsigned: list[tuple[float, str, str]] = []
        seen: set[tuple[str, float, str]] = set()

        for original_line in text.splitlines():
            line = self._normalize_line(original_line)
            lowered = line.lower()
            if len(line) < 2 or not any(ch.isdigit() for ch in line):
                continue

            has_income = any(word in lowered for word in self.INCOME_WORDS)
            has_expense = any(word in lowered for word in self.EXPENSE_WORDS)
            has_currency = any(token in lowered for token in ("$", "₽", "руб", "доллар"))

            for match in self.AMOUNT_PATTERN.finditer(line):
                raw_amount = match.group("amount")
                amount = self._clean_amount(raw_amount)
                if amount is None:
                    continue

                # Отсекаем одиночные цифры, которые OCR выхватывает из фона.
                digit_count = len(re.sub(r"\D", "", raw_amount))
                if digit_count < 3 and not (has_income or has_expense):
                    continue

                sign = match.group("sign")
                if sign == "+" or (has_income and not has_expense):
                    transaction_type = "income"
                elif sign == "-" or (has_expense and not has_income):
                    transaction_type = "expense"
                else:
                    # Без знака принимаем только явно денежные строки.
                    if has_currency and digit_count >= 3:
                        unsigned.append((amount, line, self._category(line)))
                    continue

                category = self._category(line)
                key = (transaction_type, amount, category)
                if key in seen:
                    continue
                seen.add(key)
                events.append(
                    MoneyEvent(
                        transaction_type=transaction_type,
                        amount=amount,
                        category=category,
                        description=f"Авто OCR: {line[:140]}",
                        source_text=line,
                    )
                )

        # Восстанавливаем знак у неподписанной суммы, когда в кадре уже есть
        # такая же сумма с одним знаком. Для банковского пополнения это даёт
        # пару +X и -X, которую collapse_bank_transfers свернёт в transfer.
        signed_by_amount: dict[float, set[str]] = {}
        for event in events:
            signed_by_amount.setdefault(event.amount, set()).add(event.transaction_type)

        for amount, line, category in unsigned:
            signs = signed_by_amount.get(amount, set())
            if signs == {"expense"}:
                inferred_type = "income"
            elif signs == {"income"}:
                inferred_type = "expense"
            else:
                continue

            key = (inferred_type, amount, category)
            if key in seen:
                continue
            seen.add(key)
            events.append(
                MoneyEvent(
                    transaction_type=inferred_type,
                    amount=amount,
                    category=category,
                    description=f"Авто OCR (знак восстановлен): {line[:120]}",
                    source_text=line,
                )
            )

        return events
