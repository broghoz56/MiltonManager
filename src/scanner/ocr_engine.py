"""Milton Scanner v2: распознавание цифр HUD без Tesseract.

Движок использует реальные шаблоны цифр GTA5RP, снятые с интерфейса Milton.
Он не запускает внешние программы, не требует traineddata и работает локально.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
from PIL import Image


@dataclass(frozen=True)
class TemplateReadResult:
    bank: int | None
    cash: int | None
    confidence: float
    bank_text: str = ""
    cash_text: str = ""


class OCREngine:
    """Совместимый интерфейс старого OCR, реализованный на шаблонах цифр."""

    REFERENCE_SIZE = (528, 129)
    NORMALIZED_SIZE = (24, 32)

    def __init__(self, *_, **__):
        self.project_root = Path(__file__).resolve().parents[2]
        self.templates_dir = self.project_root / "templates" / "digits"
        self.templates: list[tuple[str, np.ndarray]] = []
        self.last_error = ""
        self.last_result = TemplateReadResult(None, None, 0.0)
        self.refresh()

    @property
    def available(self) -> bool:
        return bool(self.templates)

    @property
    def status_text(self) -> str:
        if self.available:
            return "Scanner v2 готов • Tesseract не используется"
        return "Scanner v2: не найдены шаблоны цифр"

    def refresh(self) -> bool:
        self.templates.clear()
        self.last_error = ""
        try:
            for digit in "0123456789":
                folder = self.templates_dir / digit
                if not folder.exists():
                    continue
                for path in sorted(folder.glob("*.png")):
                    image = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
                    if image is None:
                        continue
                    image = self._normalize_binary(image)
                    self.templates.append((digit, image))
        except OSError as error:
            self.last_error = str(error)
        return self.available

    @classmethod
    def _normalize_binary(cls, binary: np.ndarray) -> np.ndarray:
        target_w, target_h = cls.NORMALIZED_SIZE
        binary = (binary > 0).astype(np.uint8) * 255
        ys, xs = np.where(binary > 0)
        if len(xs) == 0:
            return np.zeros((target_h, target_w), dtype=np.uint8)

        binary = binary[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        height, width = binary.shape
        scale = min(
            (target_w - 4) / max(width, 1),
            (target_h - 4) / max(height, 1),
        )
        resized_w = max(1, int(round(width * scale)))
        resized_h = max(1, int(round(height * scale)))
        resized = cv2.resize(
            binary,
            (resized_w, resized_h),
            interpolation=cv2.INTER_NEAREST,
        )

        canvas = np.zeros((target_h, target_w), dtype=np.uint8)
        offset_x = (target_w - resized_w) // 2
        offset_y = (target_h - resized_h) // 2
        canvas[
            offset_y:offset_y + resized_h,
            offset_x:offset_x + resized_w,
        ] = resized
        return canvas

    @staticmethod
    def _white_text_mask(rgb: np.ndarray, threshold: int = 135) -> np.ndarray:
        hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
        gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
        # Цифры HUD белые/серые; насыщенные синие и зелёные иконки отсекаются.
        mask = ((gray >= threshold) & (hsv[:, :, 1] <= 105)).astype(np.uint8) * 255
        return mask

    def _classify(self, glyph: np.ndarray) -> tuple[str | None, float]:
        normalized = self._normalize_binary(glyph)
        foreground = normalized > 0
        if not np.any(foreground):
            return None, 0.0

        best_digit = None
        best_score = 0.0
        for digit, template in self.templates:
            target = template > 0
            intersection = np.logical_and(foreground, target).sum()
            dice = (2.0 * intersection) / (
                foreground.sum() + target.sum() + 1e-9
            )

            # Проекции помогают отличать похожие символы: 0/8, 5/6, 1/7.
            x_a = foreground.sum(axis=0) / foreground.shape[0]
            x_b = target.sum(axis=0) / target.shape[0]
            y_a = foreground.sum(axis=1) / foreground.shape[1]
            y_b = target.sum(axis=1) / target.shape[1]
            projection = 1.0 - (
                np.abs(x_a - x_b).mean() + np.abs(y_a - y_b).mean()
            ) / 2.0
            score = float(0.86 * dice + 0.14 * projection)

            if score > best_score:
                best_score = score
                best_digit = digit

        return best_digit, best_score

    def _read_row(
        self,
        rgb: np.ndarray,
        minimum_height: int,
    ) -> tuple[str, float]:
        mask = self._white_text_mask(rgb)
        count, _, stats, _ = cv2.connectedComponentsWithStats(mask, 8)
        components: list[tuple[int, int, int, int, int, np.ndarray]] = []

        for index in range(1, count):
            x, y, width, height, area = stats[index]
            if not (
                minimum_height <= height <= 25
                and 2 <= width <= 18
                and area >= 7
            ):
                continue
            components.append(
                (x, y, width, height, area, mask[y:y + height, x:x + width])
            )

        components.sort(key=lambda item: item[0])
        digits: list[str] = []
        scores: list[float] = []
        for component in components:
            digit, score = self._classify(component[5])
            if digit is None or score < 0.60:
                continue
            digits.append(digit)
            scores.append(score)

        if not digits:
            return "", 0.0
        return "".join(digits), min(scores)

    def read_balance(self, image: Image.Image) -> TemplateReadResult:
        """Читает верхнюю строку карты и нижнюю строку наличных."""
        if not self.available:
            self.last_error = "Шаблоны цифр не загружены"
            return TemplateReadResult(None, None, 0.0)

        canonical = image.convert("RGB").resize(
            self.REFERENCE_SIZE,
            Image.Resampling.LANCZOS,
        )
        rgb = np.array(canonical)

        # Координаты привязаны к относительной зоне player_balance и поэтому
        # одинаковы после приведения к эталонному размеру.
        bank_row = rgb[57:83, 136:222]
        cash_row = rgb[84:112, 141:211]

        bank_text, bank_confidence = self._read_row(bank_row, minimum_height=8)
        cash_text, cash_confidence = self._read_row(cash_row, minimum_height=9)

        bank = int(bank_text) if 4 <= len(bank_text) <= 10 else None
        cash = int(cash_text) if 1 <= len(cash_text) <= 9 else None
        confidence = min(bank_confidence, cash_confidence)

        if bank is None or cash is None:
            self.last_error = (
                f"Неполное чтение: карта='{bank_text}', наличные='{cash_text}', "
                f"точность={confidence:.2f}"
            )
        elif confidence < 0.68:
            self.last_error = f"Низкая точность шаблонов: {confidence:.2f}"
            bank = None
            cash = None
        else:
            self.last_error = ""

        self.last_result = TemplateReadResult(
            bank=bank,
            cash=cash,
            confidence=confidence,
            bank_text=bank_text,
            cash_text=cash_text,
        )
        return self.last_result

    # Совместимость со старым ScannerEngine/UI.
    def read_balance_region(self, image: Image.Image) -> str:
        result = self.read_balance(image)
        if result.bank is None or result.cash is None:
            return ""
        return f"Карта {result.bank}\nНаличные {result.cash}"

    @staticmethod
    def has_bank_signal(_image: Image.Image) -> bool:
        return False

    @staticmethod
    def has_operations_signal(_image: Image.Image) -> bool:
        return False

    @staticmethod
    def has_any_money_signal(_image: Image.Image) -> bool:
        return False

    @staticmethod
    def read_bank_crop(_image: Image.Image) -> str:
        return ""

    @staticmethod
    def read_operations_crop(_image: Image.Image) -> str:
        return ""

    @staticmethod
    def read_money_crop(_image: Image.Image) -> str:
        return ""

    @staticmethod
    def read_money_region(_image: Image.Image) -> str:
        return ""

    def read_region(self, image: Image.Image) -> str:
        return self.read_balance_region(image)
