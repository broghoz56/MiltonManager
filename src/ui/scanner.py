import os
import subprocess
import time
import threading
from pathlib import Path

import customtkinter as ctk

from src.scanner.screen_capture import ScreenCapture
from src.scanner.scanner_engine import ScannerEngine
from src.ui.theme import (
    BACKGROUND,
    CARD,
    TEXT,
    TEXT_MUTED,
    PRIMARY,
    PRIMARY_HOVER,
    SUCCESS,
    WARNING,
    ERROR,
    BORDER,
    CARD_CORNER_RADIUS,
    BUTTON_CORNER_RADIUS,
)


class ScannerPage(ctk.CTkFrame):
    """Пассивный сканер GTA5RP без управления персонажем."""

    def __init__(self, master, config, logger, database, on_transactions_changed=None):
        super().__init__(master, fg_color=BACKGROUND, corner_radius=0)

        self.config = config
        self.logger = logger
        self.database = database
        self.on_transactions_changed = on_transactions_changed
        self.capture_service = ScreenCapture()
        self.scanner_engine = ScannerEngine(database=database, logger=logger)

        self.monitoring = False
        self.after_id = None
        self.frames_read = 0
        self.auto_operations = 0
        self.last_window_refresh = 0.0
        self.processing_frame = False
        self.pending_money_frame = None
        self.pending_latest_frame = None
        self.last_auto_capture = 0.0

        self.create_header()
        self.create_status_card()
        self.create_controls()
        self.create_work_card()
        self.create_ocr_card()
        self.refresh_window_status()
        self.refresh_ocr_status()
        self._update_balance_status()

        # Наблюдение запускается само. Пользователю больше не нужно
        # нажимать тестовый снимок или запускать сканер после каждого входа.
        self.after(800, self.start_monitoring)

    def _notify_transactions_changed(self):
        if callable(self.on_transactions_changed):
            try:
                self.on_transactions_changed()
            except Exception as error:
                self.logger.error(f"Не удалось обновить интерфейс после автооперации: {error}")

    def create_header(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=30, pady=(24, 14))

        ctk.CTkLabel(
            header,
            text="Сканер GTA5RP",
            text_color=TEXT,
            font=ctk.CTkFont(size=29, weight="bold"),
        ).pack(anchor="w")

        ctk.CTkLabel(
            header,
            text="Автоматическое считывание доходов и расходов из интерфейса игры",
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=14),
        ).pack(anchor="w", pady=(3, 0))

    def create_status_card(self):
        self.status_card = ctk.CTkFrame(
            self,
            fg_color=CARD,
            corner_radius=CARD_CORNER_RADIUS,
            border_width=1,
            border_color=BORDER,
        )
        self.status_card.pack(fill="x", padx=30, pady=(0, 14))

        self.status_indicator = ctk.CTkFrame(
            self.status_card,
            width=48,
            height=48,
            corner_radius=24,
            fg_color=WARNING,
        )
        self.status_indicator.pack(side="left", padx=20, pady=20)
        self.status_indicator.pack_propagate(False)

        self.status_icon = ctk.CTkLabel(
            self.status_indicator,
            text="!",
            text_color=TEXT,
            font=ctk.CTkFont(size=22, weight="bold"),
        )
        self.status_icon.pack(expand=True)

        info = ctk.CTkFrame(self.status_card, fg_color="transparent")
        info.pack(side="left", fill="both", expand=True, pady=18)

        self.status_title = ctk.CTkLabel(
            info,
            text="Проверка окна...",
            text_color=TEXT,
            font=ctk.CTkFont(size=17, weight="bold"),
        )
        self.status_title.pack(anchor="w")

        self.status_details = ctk.CTkLabel(
            info,
            text="",
            text_color=TEXT_MUTED,
            justify="left",
            font=ctk.CTkFont(size=13),
        )
        self.status_details.pack(anchor="w", pady=(4, 0))

    def create_controls(self):
        controls = ctk.CTkFrame(self, fg_color="transparent")
        controls.pack(fill="x", padx=30, pady=(0, 14))

        self.monitor_button = ctk.CTkButton(
            controls,
            text="▶ Запустить наблюдение",
            width=220,
            height=44,
            corner_radius=BUTTON_CORNER_RADIUS,
            fg_color=PRIMARY,
            hover_color=PRIMARY_HOVER,
            text_color=TEXT,
            font=ctk.CTkFont(size=14, weight="bold"),
            command=self.toggle_monitoring,
        )
        self.monitor_button.pack(side="left")

        ctk.CTkButton(
            controls,
            text="Обновить статус",
            width=170,
            height=44,
            corner_radius=BUTTON_CORNER_RADIUS,
            fg_color=CARD,
            hover_color=PRIMARY_HOVER,
            border_width=1,
            border_color=BORDER,
            text_color=TEXT,
            font=ctk.CTkFont(size=14, weight="bold"),
            command=self.refresh_all_statuses,
        ).pack(side="left", padx=(10, 0))

        ctk.CTkButton(
            controls,
            text="Сделать тестовый снимок",
            width=205,
            height=44,
            corner_radius=BUTTON_CORNER_RADIUS,
            fg_color=CARD,
            hover_color=PRIMARY_HOVER,
            border_width=1,
            border_color=BORDER,
            text_color=TEXT,
            font=ctk.CTkFont(size=14, weight="bold"),
            command=self.make_test_snapshot,
        ).pack(side="left", padx=(10, 0))

        self.scan_info = ctk.CTkLabel(
            controls,
            text="Наблюдение выключено",
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=13),
        )
        self.scan_info.pack(side="right")

    def create_work_card(self):
        card = ctk.CTkFrame(
            self,
            fg_color=CARD,
            corner_radius=CARD_CORNER_RADIUS,
            border_width=1,
            border_color=BORDER,
        )
        card.pack(fill="x", padx=30, pady=(0, 14))

        ctk.CTkLabel(
            card,
            text="Состояние наблюдения",
            text_color=TEXT,
            font=ctk.CTkFont(size=18, weight="bold"),
        ).pack(anchor="w", padx=22, pady=(20, 8))

        ctk.CTkLabel(
            card,
            text=(
                "Запусти наблюдение и самостоятельно переключись в GTA5RP. "
                "Пока игра находится на переднем плане, программа анализирует две зоны "
                "уведомлений. Кадры остаются только в оперативной памяти."
            ),
            text_color=TEXT_MUTED,
            justify="left",
            anchor="w",
            wraplength=820,
            font=ctk.CTkFont(size=14),
        ).pack(fill="x", padx=22, pady=(0, 18))

        stats = ctk.CTkFrame(card, fg_color=BACKGROUND, corner_radius=10)
        stats.pack(fill="x", padx=22, pady=(0, 20))

        self.engine_state = ctk.CTkLabel(
            stats,
            text="Движок: остановлен",
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=14, weight="bold"),
        )
        self.engine_state.pack(anchor="w", padx=18, pady=(16, 4))

        self.frame_state = ctk.CTkLabel(
            stats,
            text="Обработано кадров: 0",
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=13),
        )
        self.frame_state.pack(anchor="w", padx=18, pady=4)

        ctk.CTkLabel(
            stats,
            text="Хранение: только оперативная память",
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=13),
        ).pack(anchor="w", padx=18, pady=(4, 16))

    def create_ocr_card(self):
        card = ctk.CTkFrame(
            self,
            fg_color=CARD,
            corner_radius=CARD_CORNER_RADIUS,
            border_width=1,
            border_color=BORDER,
        )
        card.pack(fill="x", padx=30, pady=(0, 20))

        title_row = ctk.CTkFrame(card, fg_color="transparent")
        title_row.pack(fill="x", padx=20, pady=(16, 8))

        ctk.CTkLabel(
            title_row,
            text="Scanner v2 • распознавание без Tesseract",
            text_color=TEXT,
            font=ctk.CTkFont(size=17, weight="bold"),
        ).pack(side="left")

        self.ocr_status = ctk.CTkLabel(
            title_row,
            text="Проверка Scanner v2...",
            text_color=WARNING,
            font=ctk.CTkFont(size=12, weight="bold"),
        )
        self.ocr_status.pack(side="right")

        self.ocr_text = ctk.CTkLabel(
            card,
            text="Последний считанный баланс появится здесь.",
            text_color=TEXT_MUTED,
            justify="left",
            anchor="w",
            wraplength=780,
            font=ctk.CTkFont(size=13),
        )
        self.ocr_text.pack(fill="x", padx=20, pady=(0, 8))

        self.ocr_diagnostic = ctk.CTkLabel(
            card,
            text="Диагностика: ожидание первого кадра.",
            text_color=TEXT_MUTED,
            justify="left",
            anchor="w",
            wraplength=780,
            font=ctk.CTkFont(size=12),
        )
        self.ocr_diagnostic.pack(fill="x", padx=20, pady=(0, 10))

        self.balance_status = ctk.CTkLabel(
            card,
            text="Деньги персонажа: ещё не считаны",
            text_color=TEXT_MUTED,
            justify="left", anchor="w",
            font=ctk.CTkFont(size=13, weight="bold"),
        )
        self.balance_status.pack(fill="x", padx=20, pady=(0, 10))

        bottom = ctk.CTkFrame(card, fg_color="transparent")
        bottom.pack(fill="x", padx=20, pady=(0, 16))

        self.ocr_operations = ctk.CTkLabel(
            bottom,
            text="Автоматически добавлено операций: 0",
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=13, weight="bold"),
        )
        self.ocr_operations.pack(side="left")

        self.install_ocr_button = ctk.CTkButton(
            bottom,
            text="Tesseract не нужен",
            width=150,
            height=34,
            corner_radius=BUTTON_CORNER_RADIUS,
            fg_color=PRIMARY,
            hover_color=PRIMARY_HOVER,
            command=self.install_ocr,
        )
        self.install_ocr_button.pack(side="right")

    def make_test_snapshot(self):
        """Запускает отсчёт и снимает GTA5RP только на переднем плане."""
        if getattr(self, "snapshot_pending", False):
            return

        self.snapshot_pending = True
        self.snapshot_seconds = 4
        self.ocr_text.configure(
            text="Переключись в GTA5RP. Тестовый снимок будет сделан через 4 секунды.",
            text_color=WARNING,
        )
        self.ocr_diagnostic.configure(
            text="После нажатия Alt+Tab оставь игру на переднем плане до завершения снимка.",
            text_color=WARNING,
        )
        self._snapshot_countdown()

    def _snapshot_countdown(self):
        seconds = getattr(self, "snapshot_seconds", 0)
        if seconds > 0:
            self.scan_info.configure(
                text=f"Переключись в GTA5RP • снимок через {seconds}",
                text_color=WARNING,
            )
            self.snapshot_seconds = seconds - 1
            self.after(1000, self._snapshot_countdown)
            return

        self.scan_info.configure(text="Получение кадра GTA5RP...", text_color=WARNING)
        threading.Thread(target=self._capture_test_snapshot_worker, daemon=True).start()

    def _capture_test_snapshot_worker(self):
        try:
            image, path = self.capture_service.capture_and_save_latest(
                require_foreground=True
            )
            if image is None:
                self.after(0, self._snapshot_failed_not_foreground)
                return

            result = self.scanner_engine.process(image, force=True)
            self.after(0, lambda: self._finish_test_snapshot(result, path))
        except Exception as error:
            self.logger.error(f"Ошибка тестового снимка: {error}")
            self.after(0, lambda: self._snapshot_failed_error(str(error)))

    def _snapshot_failed_not_foreground(self):
        self.snapshot_pending = False
        self.scan_info.configure(text="GTA5RP не была активна", text_color=WARNING)
        self.ocr_text.configure(
            text="Снимок не сделан: во время захвата GTA5RP не находилась на переднем плане.",
            text_color=WARNING,
        )
        self.ocr_diagnostic.configure(
            text="Нажми кнопку ещё раз и сразу переключись в игру через Alt+Tab.",
            text_color=WARNING,
        )

    def _snapshot_failed_error(self, message):
        self.snapshot_pending = False
        self.scan_info.configure(text="Ошибка тестового снимка", text_color=ERROR)
        self.ocr_diagnostic.configure(
            text=f"Ошибка тестового снимка: {message}",
            text_color=ERROR,
        )

    def _finish_test_snapshot(self, result, path):
        self.snapshot_pending = False
        self.frames_read += 1
        self.frame_state.configure(text=f"Обработано кадров: {self.frames_read}")
        self.scan_info.configure(text="Снимок GTA5RP сохранён", text_color=SUCCESS)
        self.ocr_diagnostic.configure(
            text=(
                f"{result.diagnostic_text} Кадр игры: {path}. "
                "При ошибке: captures/player_balance_failed.png."
            ),
            text_color=SUCCESS if result.text else WARNING,
        )
        if result.text:
            self.ocr_text.configure(text=result.text[:700], text_color=TEXT)
        else:
            self.ocr_text.configure(
                text=(
                    "Кадр GTA5RP получен, но Scanner v2 не подтвердил баланс. "
                    "Проверь captures/player_balance_failed.png."
                ),
                text_color=TEXT_MUTED,
            )
        self._update_balance_status(result.balance)
        if result.saved_count:
            self.auto_operations += result.saved_count
            self.ocr_operations.configure(
                text=f"Автоматически добавлено операций: {self.auto_operations}"
            )
            self._notify_transactions_changed()
        self.logger.info(f"Тестовый кадр GTA5RP сохранён: {path}")

    def _update_balance_status(self, snapshot=None):
        data = self.database.get_player_balance()
        cash = data.get("cash")
        bank = data.get("bank")
        total = data.get("total")
        def fmt(value):
            return "—" if value is None else f"{value:,.0f}$".replace(",", " ")
        self.balance_status.configure(
            text=f"Деньги персонажа: наличные {fmt(cash)} • карта {fmt(bank)} • всего {fmt(total)}",
            text_color=SUCCESS if total is not None else TEXT_MUTED,
        )

    def refresh_all_statuses(self):
        self.refresh_window_status()
        self.refresh_ocr_status()

    def refresh_ocr_status(self):
        ready = self.scanner_engine.ocr.refresh()
        self.ocr_status.configure(
            text=self.scanner_engine.ocr.status_text,
            text_color=SUCCESS if ready else WARNING,
        )
        self.install_ocr_button.configure(
            text="Tesseract не нужен",
            state="disabled",
        )
        return ready

    def install_ocr(self):
        installer = Path(__file__).resolve().parents[2] / "install_ocr.cmd"
        if not installer.exists():
            self.ocr_status.configure(text="Установщик OCR не найден", text_color=ERROR)
            return

        self.install_ocr_button.configure(text="Установка...", state="disabled")
        self.ocr_status.configure(text="Устанавливается OCR...", text_color=WARNING)

        def run_installer():
            try:
                process = subprocess.Popen(
                    ["cmd.exe", "/c", str(installer)],
                    cwd=str(installer.parent),
                    creationflags=getattr(subprocess, "CREATE_NEW_CONSOLE", 0),
                )
                process.wait()
                self.after(0, self._finish_ocr_install, process.returncode)
            except Exception as error:
                self.logger.error(f"Не удалось запустить установку OCR: {error}")
                self.after(0, self._finish_ocr_install, 1, str(error))

        threading.Thread(target=run_installer, daemon=True).start()

    def _finish_ocr_install(self, return_code, error_text=None):
        ready = self.refresh_ocr_status()
        if ready:
            self.ocr_status.configure(text="OCR готов", text_color=SUCCESS)
            return

        self.install_ocr_button.configure(text="Tesseract не нужен", state="normal")
        if error_text:
            self.ocr_status.configure(text=f"Ошибка установки: {error_text}", text_color=ERROR)
        elif return_code != 0:
            self.ocr_status.configure(text="OCR не установился • повтори установку", text_color=ERROR)
        else:
            self.ocr_status.configure(text="OCR установлен • перезапусти Milton Manager", text_color=WARNING)

    def refresh_window_status(self):
        window = self.capture_service.finder.find_gta5rp()
        self.last_window_refresh = time.monotonic()

        if window:
            if window.is_minimized:
                self.status_indicator.configure(fg_color=WARNING)
                self.status_icon.configure(text="–")
                self.status_title.configure(text="GTA5RP найдена, но игра свёрнута")
                state = "окно свёрнуто • сканер ждёт"
            elif self.capture_service.finder.is_foreground(window):
                self.status_indicator.configure(fg_color=SUCCESS)
                self.status_icon.configure(text="✓")
                self.status_title.configure(text="GTA5RP активна")
                state = "игра на переднем плане"
            else:
                self.status_indicator.configure(fg_color=WARNING)
                self.status_icon.configure(text="–")
                self.status_title.configure(text="GTA5RP найдена")
                state = "сейчас открыто другое окно"

            self.status_details.configure(
                text=(
                    f"{window.title} • {window.process_name or 'неизвестный процесс'}\n"
                    f"Размер: {window.width} × {window.height} • {state}"
                )
            )
            return True

        self.status_indicator.configure(fg_color=WARNING)
        self.status_icon.configure(text="!")
        self.status_title.configure(text="Игровой процесс GTA5RP не найден")
        self.status_details.configure(
            text="Запусти GTA5RP и войди на сервер, затем нажми «Обновить статус»."
        )
        return False

    def toggle_monitoring(self):
        self.stop_monitoring() if self.monitoring else self.start_monitoring()

    def start_monitoring(self):
        if self.monitoring:
            return

        self.monitoring = True
        self.monitor_button.configure(
            text="■ Остановить наблюдение",
            fg_color=ERROR,
            hover_color="#C9363A",
        )
        self.scan_info.configure(text="Автонаблюдение включено", text_color=SUCCESS)
        self.engine_state.configure(
            text="Движок: запущен, ожидание игры",
            text_color=SUCCESS,
        )
        self.frame_state.configure(text=f"Обработано кадров: {self.frames_read}")
        self.ocr_operations.configure(
            text=f"Автоматически добавлено операций: {self.auto_operations}"
        )
        self.logger.info("Пассивное наблюдение за GTA5RP запущено.")
        self.run_monitor_cycle()

    def stop_monitoring(self, silent=False):
        self.monitoring = False
        if self.after_id is not None:
            try:
                self.after_cancel(self.after_id)
            except Exception:
                pass
            self.after_id = None
        if not silent and self.winfo_exists():
            self.monitor_button.configure(
                text="▶ Запустить наблюдение",
                fg_color=PRIMARY,
                hover_color=PRIMARY_HOVER,
            )
            self.scan_info.configure(text="Наблюдение выключено", text_color=TEXT_MUTED)
            self.engine_state.configure(text="Движок: остановлен", text_color=TEXT_MUTED)
            self.logger.info("Пассивное наблюдение за GTA5RP остановлено.")

    def run_monitor_cycle(self):
        """Быстрый фоновый цикл захвата. OCR выполняется не в Tkinter-потоке."""
        if not self.monitoring:
            return

        image = None
        try:
            image = self.capture_service.capture_for_processing()
        except Exception as error:
            self.logger.error(f"Ошибка чтения кадра GTA5RP: {error}")

        if image is not None:
            self.frames_read += 1
            width, height = image.size
            now = time.monotonic()

            # Автоматический контрольный кадр. Он подтверждает, что фоновый
            # захват действительно видит игру, без кнопки тестового снимка.
            if now - self.last_auto_capture >= 2.0:
                try:
                    image.save(self.capture_service.latest_path, format="PNG")
                    self.last_auto_capture = now
                except OSError as error:
                    self.logger.error(f"Не удалось сохранить контрольный кадр: {error}")

            self.scan_info.configure(text="GTA5RP считывается", text_color=SUCCESS)
            self.engine_state.configure(
                text=f"Движок: активен • кадр {width} × {height}",
                text_color=SUCCESS,
            )
            self.frame_state.configure(text=f"Обработано кадров: {self.frames_read}")

            # Денежный кадр никогда не выбрасывается, даже если OCR занят
            # чтением предыдущего кадра или баланса.
            if self.scanner_engine.available:
                priority = self.scanner_engine.has_money_signal(image)
                if not self.processing_frame:
                    self._start_frame_worker(image.copy())
                elif priority:
                    if self.pending_money_frame is not None:
                        try:
                            self.pending_money_frame.close()
                        except Exception:
                            pass
                    self.pending_money_frame = image.copy()
                else:
                    # Пока обработчик занят, сохраняем самый свежий обычный кадр.
                    # Раньше такие кадры полностью терялись, поэтому после первого
                    # запуска баланс мог обновиться только кнопкой тестового снимка.
                    if self.pending_latest_frame is not None:
                        try:
                            self.pending_latest_frame.close()
                        except Exception:
                            pass
                    self.pending_latest_frame = image.copy()
            del image
        else:
            self.scan_info.configure(
                text="Фоновое наблюдение • ожидание GTA5RP",
                text_color=WARNING,
            )
            self.engine_state.configure(
                text="Движок: ждёт активное окно игры",
                text_color=WARNING,
            )

        if time.monotonic() - self.last_window_refresh >= 5:
            self.refresh_window_status()

        # Короткие уведомления нельзя проверять раз в 3 секунды.
        self.after_id = self.after(120, self.run_monitor_cycle)

    def _start_frame_worker(self, image):
        self.processing_frame = True
        threading.Thread(
            target=self._process_frame_worker,
            args=(image,),
            daemon=True,
        ).start()

    def _process_frame_worker(self, image):
        try:
            result = self.scanner_engine.process(image, force=False)
            self.after(0, lambda r=result: self._apply_background_result(r))
        except Exception as error:
            self.logger.error(f"Ошибка фонового OCR: {error}")
            self.after(0, lambda e=str(error): self._apply_background_error(e))
        finally:
            try:
                image.close()
            except Exception:
                pass

    def _apply_background_result(self, result):
        self.processing_frame = False
        if not self.winfo_exists():
            return
        diagnostic_color = SUCCESS if result.events or result.saved_count else TEXT_MUTED
        self.ocr_diagnostic.configure(
            text=result.diagnostic_text,
            text_color=diagnostic_color,
        )
        if result.text:
            self.ocr_text.configure(text=result.text[:700], text_color=TEXT)
        self._update_balance_status(result.balance)
        if result.saved_count:
            self.auto_operations += result.saved_count
            self.ocr_operations.configure(
                text=f"Автоматически добавлено операций: {self.auto_operations}"
            )
            self.logger.info(
                f"Фоновый сканер записал операций: {result.saved_count}"
            )
            self._notify_transactions_changed()
        self._launch_pending_money_frame()

    def _launch_pending_money_frame(self):
        if self.processing_frame:
            return
        if self.pending_money_frame is not None:
            image = self.pending_money_frame
            self.pending_money_frame = None
            self._start_frame_worker(image)
            return
        if self.pending_latest_frame is not None:
            image = self.pending_latest_frame
            self.pending_latest_frame = None
            self._start_frame_worker(image)

    def _apply_background_error(self, message):
        self.processing_frame = False
        if not self.winfo_exists():
            return
        self.ocr_status.configure(text=f"Ошибка OCR: {message}", text_color=ERROR)
        self.ocr_diagnostic.configure(text=message, text_color=ERROR)
        self._launch_pending_money_frame()

    def destroy(self):
        self.stop_monitoring(silent=True)
        super().destroy()
