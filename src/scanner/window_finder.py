"""Поиск настоящего игрового окна GTA V/RAGE MP через WinAPI."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

try:
    import ctypes
    from ctypes import wintypes
except ImportError:  # pragma: no cover
    ctypes = None
    wintypes = None


@dataclass(frozen=True)
class GameWindow:
    hwnd: int
    title: str
    left: int
    top: int
    width: int
    height: int
    is_minimized: bool = False
    process_name: str = ""
    class_name: str = ""


class WindowFinder:
    GAME_EXECUTABLES = {
        "gta5.exe",
        "playgtav.exe",
        "ragemp_v.exe",
        "ragemp_v_legacy.exe",
    }
    GAME_CLASSES = {"grcwindow", "ragewindow"}
    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000

    def __init__(self):
        self._enable_dpi_awareness()

    @staticmethod
    def _enable_dpi_awareness():
        if ctypes is None:
            return
        for action in (
            lambda: ctypes.windll.user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4)),
            lambda: ctypes.windll.shcore.SetProcessDpiAwareness(2),
            lambda: ctypes.windll.user32.SetProcessDPIAware(),
        ):
            try:
                action()
                return
            except Exception:
                continue

    @staticmethod
    def _get_window_text(hwnd: int) -> str:
        length = ctypes.windll.user32.GetWindowTextLengthW(hwnd)
        buffer = ctypes.create_unicode_buffer(max(1, length + 1))
        ctypes.windll.user32.GetWindowTextW(hwnd, buffer, len(buffer))
        return buffer.value.strip()

    @staticmethod
    def _get_class_name(hwnd: int) -> str:
        buffer = ctypes.create_unicode_buffer(256)
        ctypes.windll.user32.GetClassNameW(hwnd, buffer, len(buffer))
        return buffer.value.strip()

    def _get_process_name(self, hwnd: int) -> str:
        pid = wintypes.DWORD()
        ctypes.windll.user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        if not pid.value:
            return ""
        process = ctypes.windll.kernel32.OpenProcess(
            self.PROCESS_QUERY_LIMITED_INFORMATION,
            False,
            pid.value,
        )
        if not process:
            return ""
        try:
            size = wintypes.DWORD(32768)
            buffer = ctypes.create_unicode_buffer(size.value)
            ok = ctypes.windll.kernel32.QueryFullProcessImageNameW(
                process,
                0,
                buffer,
                ctypes.byref(size),
            )
            return Path(buffer.value).name.lower() if ok else ""
        finally:
            ctypes.windll.kernel32.CloseHandle(process)

    @staticmethod
    def _client_region(hwnd: int):
        rect = wintypes.RECT()
        if not ctypes.windll.user32.GetClientRect(hwnd, ctypes.byref(rect)):
            return None
        top_left = wintypes.POINT(rect.left, rect.top)
        bottom_right = wintypes.POINT(rect.right, rect.bottom)
        ctypes.windll.user32.ClientToScreen(hwnd, ctypes.byref(top_left))
        ctypes.windll.user32.ClientToScreen(hwnd, ctypes.byref(bottom_right))
        width = int(bottom_right.x - top_left.x)
        height = int(bottom_right.y - top_left.y)
        if width < 100 or height < 100:
            return None
        return int(top_left.x), int(top_left.y), width, height

    @staticmethod
    def _window_region(hwnd: int):
        rect = wintypes.RECT()
        if not ctypes.windll.user32.GetWindowRect(hwnd, ctypes.byref(rect)):
            return 0, 0, 0, 0
        return (
            int(rect.left),
            int(rect.top),
            max(0, int(rect.right - rect.left)),
            max(0, int(rect.bottom - rect.top)),
        )

    def find_gta5rp(self):
        if ctypes is None or wintypes is None:
            return None

        user32 = ctypes.windll.user32
        found: list[tuple[int, GameWindow]] = []
        callback_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

        def callback(hwnd, _lparam):
            process_name = self._get_process_name(hwnd)
            class_name = self._get_class_name(hwnd)
            process_match = process_name in self.GAME_EXECUTABLES
            class_match = class_name.lower() in self.GAME_CLASSES
            if not process_match and not class_match:
                return True

            minimized = bool(user32.IsIconic(hwnd))
            region = self._client_region(hwnd)
            if region is None:
                region = self._window_region(hwnd)
            left, top, width, height = region

            score = 0
            if process_name == "gta5.exe":
                score += 10000
            elif process_match:
                score += 8000
            if class_name.lower() == "grcwindow":
                score += 9000
            elif class_match:
                score += 7000
            score += min((width * height) // 10000, 500)

            found.append(
                (
                    score,
                    GameWindow(
                        hwnd=int(hwnd),
                        title=self._get_window_text(hwnd) or "GTA V",
                        left=left,
                        top=top,
                        width=width,
                        height=height,
                        is_minimized=minimized,
                        process_name=process_name,
                        class_name=class_name,
                    ),
                )
            )
            return True

        callback_ref = callback_type(callback)
        user32.EnumWindows(callback_ref, 0)
        if not found:
            return None
        found.sort(key=lambda item: item[0], reverse=True)
        return found[0][1]

    @staticmethod
    def is_foreground(window):
        if ctypes is None or window is None:
            return False
        return int(ctypes.windll.user32.GetForegroundWindow() or 0) == int(window.hwnd)
