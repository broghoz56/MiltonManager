"""Пассивный захват полного экрана, на котором открыта GTA5RP."""

from pathlib import Path

from PIL import Image

from src.scanner.window_finder import WindowFinder

try:
    import mss
except ImportError:
    mss = None


class ScreenCapture:
    """Захватывает весь монитор с GTA5RP одним кадром."""

    def __init__(self, capture_dir="captures"):
        self.finder = WindowFinder()
        self.capture_dir = Path(capture_dir)
        self.capture_dir.mkdir(parents=True, exist_ok=True)
        self.latest_path = self.capture_dir / "latest_gta5rp.png"

    @staticmethod
    def _window_center(window):
        return (
            int(window.left + window.width / 2),
            int(window.top + window.height / 2),
        )

    @classmethod
    def _monitor_for_window(cls, monitors, window):
        """Возвращает монитор, внутри которого находится центр окна GTA5RP."""
        center_x, center_y = cls._window_center(window)
        physical_monitors = monitors[1:] if len(monitors) > 1 else monitors

        for monitor in physical_monitors:
            left = int(monitor["left"])
            top = int(monitor["top"])
            right = left + int(monitor["width"])
            bottom = top + int(monitor["height"])
            if left <= center_x < right and top <= center_y < bottom:
                return {
                    "left": left,
                    "top": top,
                    "width": int(monitor["width"]),
                    "height": int(monitor["height"]),
                }

        # Безопасный запасной вариант: основной монитор.
        monitor = physical_monitors[0]
        return {
            "left": int(monitor["left"]),
            "top": int(monitor["top"]),
            "width": int(monitor["width"]),
            "height": int(monitor["height"]),
        }

    def capture(self, require_foreground=False):
        """Возвращает один полный кадр монитора с GTA5RP."""
        if mss is None:
            raise RuntimeError(
                "Не установлен модуль mss. Выполни: python -m pip install mss"
            )

        window = self.finder.find_gta5rp()
        if window is None:
            return None

        if window.is_minimized:
            return None

        if require_foreground and not self.finder.is_foreground(window):
            return None

        with mss.mss() as capturer:
            region = self._monitor_for_window(capturer.monitors, window)
            raw = capturer.grab(region)

        return Image.frombytes(
            "RGB",
            raw.size,
            raw.bgra,
            "raw",
            "BGRX",
        )

    def capture_for_processing(self):
        """Снимает полный монитор только когда GTA5RP на переднем плане."""
        return self.capture(require_foreground=True)

    def capture_and_save_latest(self, require_foreground=True):
        """Сохраняет единственный полный кадр, перезаписывая предыдущий."""
        image = self.capture(require_foreground=require_foreground)
        if image is None:
            return None, None

        image.save(self.latest_path, format="PNG", optimize=True)
        return image, self.latest_path
