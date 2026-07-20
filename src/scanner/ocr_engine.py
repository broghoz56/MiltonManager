"""OCR для денежных уведомлений GTA5RP.

Tesseract и его языковые файлы определяются автоматически. Модуль поддерживает
обычную установку, WinGet, Scoop и локальную папку ``ocr_data`` проекта.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import cv2
import numpy as np
import pytesseract
from PIL import Image

try:
    import winreg
except ImportError:  # pragma: no cover - приложение предназначено для Windows
    winreg = None


class OCREngine:
    WINDOWS_CANDIDATES = (
        Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe"),
        Path(r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe"),
        Path.home() / "AppData/Local/Programs/Tesseract-OCR/tesseract.exe",
        Path.home() / "AppData/Local/Tesseract-OCR/tesseract.exe",
        Path.home() / "scoop/apps/tesseract/current/tesseract.exe",
    )

    def __init__(self, language: str = "rus+eng"):
        self.language = language
        self.executable: Path | None = None
        self.tessdata_dir: Path | None = None
        self.installed_languages: set[str] = set()
        self.project_root = Path(__file__).resolve().parents[2]
        self.local_tessdata = self.project_root / "ocr_data"
        self.path_file = self.project_root / "ocr_path.txt"
        self.last_error = ""
        self.refresh()

    @staticmethod
    def _as_executable(value: str | Path | None) -> Path | None:
        if not value:
            return None
        raw = os.path.expandvars(os.path.expanduser(str(value).strip().strip('"')))
        path = Path(raw)
        if path.is_dir():
            path = path / "tesseract.exe"
        try:
            return path.resolve() if path.is_file() else None
        except OSError:
            return None

    @staticmethod
    def _as_directory(value: str | Path | None) -> Path | None:
        if not value:
            return None
        raw = os.path.expandvars(os.path.expanduser(str(value).strip().strip('"')))
        path = Path(raw)
        try:
            return path.resolve() if path.is_dir() else None
        except OSError:
            return None

    def _saved_candidate(self) -> Path | None:
        try:
            return self._as_executable(self.path_file.read_text(encoding="utf-8"))
        except (OSError, UnicodeError):
            return None

    @staticmethod
    def _registry_candidates() -> list[Path]:
        if winreg is None:
            return []
        candidates: list[Path] = []
        direct_keys = (
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Tesseract-OCR"),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Tesseract-OCR"),
            (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Tesseract-OCR"),
        )
        for root, key_name in direct_keys:
            try:
                with winreg.OpenKey(root, key_name) as key:
                    for value_name in (None, "Path", "InstallDir", "InstallPath"):
                        try:
                            value, _ = winreg.QueryValueEx(key, value_name)
                        except OSError:
                            continue
                        candidates.append(Path(str(value)))
            except OSError:
                continue

        uninstall_roots = (
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"),
            (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
        )
        for root, base_name in uninstall_roots:
            try:
                with winreg.OpenKey(root, base_name) as base:
                    count = winreg.QueryInfoKey(base)[0]
                    for index in range(count):
                        try:
                            sub_name = winreg.EnumKey(base, index)
                            with winreg.OpenKey(base, sub_name) as sub:
                                display, _ = winreg.QueryValueEx(sub, "DisplayName")
                                if "tesseract" not in str(display).lower():
                                    continue
                                for name in ("InstallLocation", "DisplayIcon"):
                                    try:
                                        value, _ = winreg.QueryValueEx(sub, name)
                                    except OSError:
                                        continue
                                    candidates.append(Path(str(value).split(",")[0].strip('"')))
                        except OSError:
                            continue
            except OSError:
                continue
        return candidates

    @staticmethod
    def _winget_candidates() -> list[Path]:
        roots = (
            Path.home() / "AppData/Local/Microsoft/WinGet/Packages",
            Path.home() / "AppData/Local/Microsoft/WinGet/Links",
            Path(r"C:\Program Files\WinGet\Packages"),
        )
        results: list[Path] = []
        for root in roots:
            if not root.exists():
                continue
            direct = root / "tesseract.exe"
            if direct.is_file():
                results.append(direct)
            try:
                results.extend(root.glob("**/tesseract.exe"))
            except OSError:
                continue
        return results

    def _find_tesseract(self) -> Path | None:
        candidates: list[str | Path | None] = [
            os.environ.get("TESSERACT_CMD"),
            self._saved_candidate(),
            shutil.which("tesseract"),
            *self.WINDOWS_CANDIDATES,
            *self._registry_candidates(),
            *self._winget_candidates(),
        ]
        for candidate in candidates:
            executable = self._as_executable(candidate)
            if executable:
                return executable
        return None

    @staticmethod
    def _contains_languages(path: Path) -> bool:
        try:
            return path.is_dir() and any(path.glob("*.traineddata"))
        except OSError:
            return False

    def _find_tessdata(self, executable: Path) -> Path | None:
        """Находит папку tessdata рядом с найденным Tesseract или в системе."""
        env_value = os.environ.get("TESSDATA_PREFIX")
        candidates: list[Path | None] = [
            executable.parent / "tessdata",
            executable.parent.parent / "tessdata",
            Path(r"C:\Program Files\Tesseract-OCR\tessdata"),
            Path(r"C:\Program Files (x86)\Tesseract-OCR\tessdata"),
            Path.home() / "AppData/Local/Programs/Tesseract-OCR/tessdata",
            Path.home() / "AppData/Local/Tesseract-OCR/tessdata",
            Path.home() / "scoop/apps/tesseract/current/tessdata",
            self._as_directory(env_value),
            self.local_tessdata,
        ]

        # Некоторые установщики ошибочно сохраняют TESSDATA_PREFIX как корень
        # Tesseract. Проверяем также вложенную папку tessdata.
        if env_value:
            env_dir = self._as_directory(env_value)
            if env_dir:
                candidates.append(env_dir / "tessdata")

        for candidate in candidates:
            if candidate and self._contains_languages(candidate):
                try:
                    return candidate.resolve()
                except OSError:
                    return candidate

        # Последний безопасный поиск только рядом с найденным executable.
        try:
            for candidate in executable.parent.glob("**/tessdata"):
                if self._contains_languages(candidate):
                    return candidate.resolve()
        except OSError:
            pass
        return None

    def _tessdata_config(self) -> str:
        # Не передаём --tessdata-dir через командную строку. На Windows
        # pytesseract/Tesseract иногда оставляет кавычку частью пути и пытается
        # открыть файл вида: "C:\\...\\ocr_data"/rus.traineddata.
        # Путь уже задаётся через TESSDATA_PREFIX в refresh(), что работает
        # надёжнее и корректно поддерживает папки с пробелами.
        return ""

    def _load_languages(self) -> set[str]:
        """Читает доступные языки напрямую из выбранной папки tessdata.

        Это исключает ошибку Windows, когда кавычка случайно становится частью
        TESSDATA_PREFIX и Tesseract не может открыть traineddata.
        """
        if not self.tessdata_dir:
            return set()
        try:
            return {path.stem for path in self.tessdata_dir.glob("*.traineddata")}
        except OSError as error:
            self.last_error = f"Не удалось прочитать языки OCR: {error}"
            return set()

    def _run_tesseract(self, image: Image.Image, psm: int, whitelist: str) -> str:
        """Запускает tesseract напрямую без сборки строки командной строки.

        Аргументы передаются списком subprocess, поэтому пути с пробелами и
        кириллицей не ломаются и кавычки не попадают внутрь имени файла.
        Для денежных значений всегда используется eng: русская модель цифрам
        не нужна и раньше именно её загрузка останавливала весь OCR.
        """
        if not self.executable or not self.tessdata_dir:
            return ""
        language = "eng" if "eng" in self.installed_languages else self._language()
        if not language:
            self.last_error = "OCR не нашёл язык eng"
            return ""

        temp_path = None
        try:
            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as temp:
                temp_path = Path(temp.name)
            image.save(temp_path, format="PNG")
            command = [
                str(self.executable), str(temp_path), "stdout",
                "--tessdata-dir", str(self.tessdata_dir),
                "-l", language,
                "--oem", "3",
                "--psm", str(psm),
                "-c", f"tessedit_char_whitelist={whitelist}",
                "-c", "classify_bln_numeric_mode=1",
            ]
            completed = subprocess.run(
                command,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=15,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            if completed.returncode != 0:
                self.last_error = completed.stderr.strip() or f"Tesseract завершился с кодом {completed.returncode}"
                return ""
            return completed.stdout.strip()
        except Exception as error:
            self.last_error = f"Ошибка запуска Tesseract: {error}"
            return ""
        finally:
            if temp_path:
                try:
                    temp_path.unlink(missing_ok=True)
                except OSError:
                    pass

    def refresh(self) -> bool:
        """Повторно находит Tesseract и tessdata без перезапуска приложения."""
        self.last_error = ""
        self.executable = self._find_tesseract()
        self.tessdata_dir = None
        self.installed_languages = set()

        if not self.executable:
            return False

        pytesseract.pytesseract.tesseract_cmd = str(self.executable)
        try:
            pytesseract.get_tesseract_version()
        except Exception as error:
            self.last_error = f"Tesseract не запускается: {error}"
            self.executable = None
            return False

        self.tessdata_dir = self._find_tessdata(self.executable)
        if not self.tessdata_dir:
            self.last_error = "Не найдена папка tessdata с языковыми файлами"
            return False

        # Не полагаемся на глобальный TESSDATA_PREFIX: он мог остаться
        # повреждённым от старой установки. Каждому OCR-запуску tessdata
        # передаётся отдельным аргументом subprocess.
        os.environ.pop("TESSDATA_PREFIX", None)
        self.installed_languages = self._load_languages()
        if not self.installed_languages:
            return False
        if "eng" not in self.installed_languages:
            self.last_error = "В tessdata нет обязательного языка eng"
            return False

        try:
            self.path_file.write_text(str(self.executable), encoding="utf-8")
        except OSError:
            pass
        return True

    @property
    def available(self) -> bool:
        return bool(self.executable and self.tessdata_dir and self.installed_languages)

    @property
    def status_text(self) -> str:
        if self.available:
            langs = "+".join(lang for lang in ("rus", "eng") if lang in self.installed_languages)
            return f"OCR готов • {langs or 'eng'} • {self.executable.name}"
        if self.executable and self.last_error:
            return f"OCR: {self.last_error}"
        if self.last_error:
            return f"OCR найден, но не готов: {self.last_error}"
        return "OCR не установлен"

    def _language(self) -> str | None:
        requested = [lang for lang in self.language.split("+") if lang in self.installed_languages]
        if requested:
            return "+".join(requested)
        if "eng" in self.installed_languages:
            return "eng"
        if "rus" in self.installed_languages:
            return "rus"
        return None

    @staticmethod
    def _money_color_masks(image: Image.Image) -> dict[str, np.ndarray]:
        rgb = np.array(image.convert("RGB"))
        hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
        green = cv2.inRange(hsv, np.array([38, 90, 90]), np.array([100, 255, 255]))
        red = cv2.bitwise_or(
            cv2.inRange(hsv, np.array([0, 95, 95]), np.array([16, 255, 255])),
            cv2.inRange(hsv, np.array([164, 95, 95]), np.array([179, 255, 255])),
        )
        return {"+": green, "-": red}

    @staticmethod
    def _icon_components(mask: np.ndarray) -> list[tuple[int, int, int, int, int]]:
        count, _, stats, _ = cv2.connectedComponentsWithStats(mask, 8)
        result: list[tuple[int, int, int, int, int]] = []
        for x, y, width, height, area in stats[1:count]:
            x, y, width, height, area = map(int, (x, y, width, height, area))
            ratio = width / max(height, 1)
            if 17 <= width <= 58 and 17 <= height <= 58 and area >= 105 and 0.48 <= ratio <= 1.95:
                result.append((x, y, width, height, area))
        return result

    def _ocr_digits_from_icon(self, rgb: np.ndarray, component, forced_sign: str) -> str:
        x, y, width, height, _ = component
        image_height, image_width = rgb.shape[:2]
        left = max(0, x - 5)
        top = max(0, y - 10)
        right = min(image_width, x + max(210, width + 185))
        bottom = min(image_height, y + height + 10)
        crop = rgb[top:bottom, left:right]
        if crop.size == 0:
            return ""

        enlarged = cv2.resize(crop, None, fx=4.0, fy=4.0, interpolation=cv2.INTER_CUBIC)
        gray = cv2.cvtColor(enlarged, cv2.COLOR_RGB2GRAY)
        variants: list[np.ndarray] = [enlarged]
        for threshold in (105, 125, 145, 165, 185):
            _, binary = cv2.threshold(gray, threshold, 255, cv2.THRESH_BINARY)
            variants.extend((binary, cv2.bitwise_not(binary)))

        best_digits = ""
        best_score = -1
        config = (
            "--oem 3 --psm 7 "
            "-c tessedit_char_whitelist=0123456789$ "
            f"{self._tessdata_config()}"
        ).strip()
        for variant in variants:
            raw = self._run_tesseract(Image.fromarray(variant), psm=7, whitelist="0123456789$")
            if not raw:
                continue
            digits = "".join(ch for ch in raw if ch.isdigit())
            if not digits:
                continue
            score = len(digits)
            if "$" in raw:
                score += 20
            if 2 <= len(digits) <= 10:
                score += 5
            if score > best_score:
                best_score = score
                best_digits = digits

        if not best_digits:
            return ""
        # Частая ошибка Tesseract: символ $ превращается в последнюю 5 или 8.
        if len(best_digits) >= 4 and best_digits[-1] in "58":
            shortened = best_digits[:-1]
            if shortened and int(shortened) > 0:
                best_digits = shortened
        value = int(best_digits)
        if value <= 0 or value > 10_000_000_000:
            return ""
        return f"{forced_sign}{value}$"

    def _read_icon_money_lines(self, image: Image.Image) -> list[str]:
        rgb = np.array(image.convert("RGB"))
        lines: list[str] = []
        for sign, mask in self._money_color_masks(image).items():
            for component in self._icon_components(mask):
                line = self._ocr_digits_from_icon(rgb, component, sign)
                if line and line not in lines:
                    lines.append(line)
        return lines

    def has_bank_signal(self, image: Image.Image) -> bool:
        masks = self._money_color_masks(image)
        return bool(self._icon_components(masks["+"]) and self._icon_components(masks["-"]))

    def has_operations_signal(self, image: Image.Image) -> bool:
        masks = self._money_color_masks(image)
        return any(self._icon_components(mask) for mask in masks.values())

    def has_any_money_signal(self, image: Image.Image) -> bool:
        return self.has_bank_signal(image) or self.has_operations_signal(image)

    @staticmethod
    def _normalize_bank_pair(lines: list[str]) -> list[str]:
        parsed: list[tuple[str, str]] = []
        for line in lines:
            sign = "+" if line.startswith("+") else "-"
            digits = "".join(ch for ch in line if ch.isdigit())
            if digits:
                parsed.append((sign, digits))
        plus = [digits for sign, digits in parsed if sign == "+"]
        minus = [digits for sign, digits in parsed if sign == "-"]
        for left in plus:
            for right in minus:
                candidates = {left, right}
                if left == right:
                    return [f"+{left}$", f"-{right}$"]
                if left.endswith(("5", "8")) and left[:-1] == right:
                    return [f"+{right}$", f"-{right}$"]
                if right.endswith(("5", "8")) and right[:-1] == left:
                    return [f"+{left}$", f"-{left}$"]
        return lines

    def read_bank_crop(self, image: Image.Image) -> str:
        if not self.available or not self._language():
            return ""
        return "\n".join(self._normalize_bank_pair(self._read_icon_money_lines(image)))

    def read_operations_crop(self, image: Image.Image) -> str:
        if not self.available or not self._language():
            return ""
        lines = self._read_icon_money_lines(image)
        # В обычной зоне должно быть одно событие. Берём самое длинное число.
        if not lines:
            return ""
        lines.sort(key=lambda value: len("".join(ch for ch in value if ch.isdigit())), reverse=True)
        return lines[0]

    def read_money_crop(self, image: Image.Image) -> str:
        return "\n".join(self._read_icon_money_lines(image))

    def read_money_region(self, image: Image.Image) -> str:
        return self.read_money_crop(image)

    def _ocr_balance_row(self, row: np.ndarray) -> str:
        """Быстро распознаёт одну строку HUD с суммой.

        Старая версия запускала Tesseract больше ста раз для одного баланса,
        из-за чего поток сканера мог зависать на минуты. Здесь используются
        только несколько проверенных вариантов и ранний выход при результате
        со знаком доллара.
        """
        if row.size == 0:
            return ""

        enlarged = cv2.resize(row, None, fx=6.0, fy=6.0, interpolation=cv2.INTER_CUBIC)
        gray = cv2.cvtColor(enlarged, cv2.COLOR_RGB2GRAY)
        variants: list[np.ndarray] = [gray]
        for threshold in (90, 110, 170):
            _, binary = cv2.threshold(gray, threshold, 255, cv2.THRESH_BINARY)
            variants.append(binary)

        candidates: list[str] = []
        errors: list[str] = []
        for psm in (7, 8, 13):
            for variant in variants:
                raw = self._run_tesseract(
                    Image.fromarray(variant), psm=psm, whitelist="0123456789$"
                )
                if not raw:
                    if self.last_error:
                        errors.append(self.last_error)
                    continue

                digits = "".join(ch for ch in raw if ch.isdigit())
                if not digits:
                    continue

                # Результат со знаком $ является самым надёжным. В этом случае
                # не отрезаем последнюю 5/8 — это настоящая цифра суммы.
                if "$" in raw and 0 < int(digits) <= 10_000_000_000:
                    self.last_error = ""
                    return str(int(digits))

                candidates.append(digits)
                # Без символа $ возможна типичная подмена $ на последнюю 5/8.
                if len(digits) > 2 and digits[-1] in "58":
                    shortened = digits[:-1]
                    if shortened and 0 < int(shortened) <= 10_000_000_000:
                        candidates.append(shortened)

        valid = [value for value in candidates if 0 < int(value) <= 10_000_000_000]
        if not valid:
            self.last_error = (
                f"Ошибка распознавания баланса: {errors[-1]}"
                if errors else "OCR не обнаружил цифры в строке баланса"
            )
            return ""

        counts: dict[str, int] = {}
        for value in valid:
            counts[value] = counts.get(value, 0) + 1

        # При одинаковом числе голосов выбираем более длинное число.
        # Старая версия делала наоборот и поэтому могла выбрать 400 вместо
        # корректного 4000, когда разные режимы OCR дали оба варианта.
        best = max(counts, key=lambda value: (counts[value], len(value)))
        self.last_error = ""
        return str(int(best))

    def read_balance_region(self, image: Image.Image) -> str:
        """Читает две строки постоянного HUD: сверху карта, снизу наличные.

        Координаты заданы внутри широкой нижней правой зоны, поэтому сохраняют
        работу при любом разрешении с одинаковым масштабом интерфейса GTA5RP.
        Иконки намеренно исключены: они раньше превращались OCR в лишние цифры.
        """
        if not self.available or not self._language():
            return ""

        rgb = np.array(image.convert("RGB"))
        height, width = rgb.shape[:2]
        if width < 80 or height < 40:
            return ""

        # По реальному HUD Milton: текст начинается примерно после 19% ширины
        # обрезанной зоны. Верхняя строка — карта, нижняя — наличные.
        left = int(width * 0.19)
        right = int(width * 0.58)
        bank_row = rgb[int(height * 0.335):int(height * 0.605), left:int(width * 0.54)]
        cash_row = rgb[int(height * 0.58):int(height * 0.94), left:right]

        bank = self._ocr_balance_row(bank_row)
        cash = self._ocr_balance_row(cash_row)

        # Запасные более широкие строки для другого масштаба HUD.
        if not bank:
            bank = self._ocr_balance_row(
                rgb[int(height * 0.27):int(height * 0.66), int(width * 0.16):int(width * 0.66)]
            )
        if not cash:
            cash = self._ocr_balance_row(
                rgb[int(height * 0.55):int(height * 0.98), int(width * 0.16):int(width * 0.66)]
            )

        lines: list[str] = []
        if bank:
            lines.append(f"BANK {bank}$")
        if cash:
            lines.append(f"CASH {cash}$")
        return "\n".join(lines)

    def read_region(self, image: Image.Image) -> str:
        return self.read_money_region(image)
