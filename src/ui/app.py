import customtkinter as ctk

from src.ui.dashboard import Dashboard
from src.ui.transaction_history import TransactionHistory
from src.ui.analytics import Analytics
from src.ui.fishing import FishingPage
from src.ui.trucking import TruckingPage
from src.ui.scanner import ScannerPage

from src.ui.theme import (
    PRIMARY,
    PRIMARY_HOVER,
    BACKGROUND,
    SIDEBAR,
    CARD,
    CARD_HOVER,
    TEXT,
    TEXT_MUTED,
    SUCCESS,
    WARNING,
    ERROR,
    BORDER,
    WINDOW_WIDTH,
    WINDOW_HEIGHT,
    SIDEBAR_WIDTH,
    CARD_CORNER_RADIUS,
    BUTTON_CORNER_RADIUS,
)

from src.core.database import Database
from src.core.config_manager import ConfigManager
from src.core.logger import Logger
from src.scanner.window_finder import WindowFinder


class MiltonManagerApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.withdraw()

        self.database = Database()
        self.logger = Logger()
        self.config = ConfigManager()
        self.window_finder = WindowFinder()

        self.nav_buttons = []
        self.active_button = None
        self.current_page = None

        ctk.set_appearance_mode("dark")

        self.title("Milton Manager")
        self.configure(fg_color=BACKGROUND)

        self.geometry(
            f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}"
        )
        self.minsize(1000, 650)

        self.create_layout()

        self.after_idle(self.show_centered)

        self.logger.info(
            "Графическое приложение Milton Manager запущено."
        )

    def show_centered(self):
        self.update_idletasks()

        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()

        x = max(0, (screen_width - WINDOW_WIDTH) // 2)
        y = max(0, (screen_height - WINDOW_HEIGHT) // 2 - 35)

        self.geometry(
        f"{WINDOW_WIDTH}x{WINDOW_HEIGHT}+{x}+{y}"
        )

        self.deiconify()
        self.lift()
        self.focus_force()

    def create_layout(self):
        # =========================
        # Левая панель
        # =========================

        self.sidebar = ctk.CTkFrame(
            self,
            width=SIDEBAR_WIDTH,
            fg_color=SIDEBAR,
            corner_radius=0,
            border_width=0,
        )
        self.sidebar.pack(
            side="left",
            fill="y",
        )
        self.sidebar.pack_propagate(False)

        # =========================
        # Основная область
        # =========================

        self.content = ctk.CTkFrame(
            self,
            fg_color=BACKGROUND,
            corner_radius=0,
        )
        self.content.pack(
            side="right",
            fill="both",
            expand=True,
        )

        self.create_sidebar_header()
        self.create_navigation()
        self.create_sidebar_footer()

        # Сканер создаётся один раз и продолжает работать в фоне при
        # переходах между страницами. Раньше он уничтожался вместе со
        # страницей, из-за чего наблюдение сбрасывалось.
        self.scanner_page = ScannerPage(
            self.content,
            config=self.config,
            logger=self.logger,
            database=self.database,
            on_transactions_changed=self.refresh_visible_finance_page,
        )

        self.show_home()

    def create_sidebar_header(self):
        header = ctk.CTkFrame(
            self.sidebar,
            fg_color="transparent",
        )
        header.pack(
            fill="x",
            padx=20,
            pady=(28, 24),
        )

        logo = ctk.CTkFrame(
            header,
            width=48,
            height=48,
            fg_color=PRIMARY,
            corner_radius=12,
        )
        logo.pack(side="left")
        logo.pack_propagate(False)

        ctk.CTkLabel(
            logo,
            text="M",
            text_color=TEXT,
            font=ctk.CTkFont(
                size=25,
                weight="bold",
            ),
        ).pack(expand=True)

        title_frame = ctk.CTkFrame(
            header,
            fg_color="transparent",
        )
        title_frame.pack(
            side="left",
            padx=(12, 0),
        )

        ctk.CTkLabel(
            title_frame,
            text="MILTON",
            text_color=TEXT,
            font=ctk.CTkFont(
                size=18,
                weight="bold",
            ),
        ).pack(anchor="w")

        ctk.CTkLabel(
            title_frame,
            text="MANAGER",
            text_color=PRIMARY,
            font=ctk.CTkFont(
                size=12,
                weight="bold",
            ),
        ).pack(anchor="w")

        ctk.CTkFrame(
            self.sidebar,
            height=1,
            fg_color=BORDER,
        ).pack(
            fill="x",
            padx=18,
            pady=(0, 18),
        )

    def create_navigation(self):
        navigation = ctk.CTkFrame(
            self.sidebar,
            fg_color="transparent",
        )
        navigation.pack(
            fill="x",
            padx=14,
        )

        ctk.CTkLabel(
            navigation,
            text="НАВИГАЦИЯ",
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(
                size=11,
                weight="bold",
            ),
        ).pack(
            anchor="w",
            padx=10,
            pady=(0, 8),
        )

        self.home_button = self.create_nav_button(
            navigation,
            text="⌂  Главная",
            command=self.show_home,
        )

        self.history_button = self.create_nav_button(
            navigation,
            text="▤  История операций",
            command=self.show_transaction_history,
        )

        self.analytics_button = self.create_nav_button(
            navigation,
            text="▥  Аналитика",
            command=self.show_analytics,
        )

        self.fishing_button = self.create_nav_button(
            navigation,
            text="◈  Рыбалка",
            command=self.show_fishing,
        )

        self.trucking_button = self.create_nav_button(
            navigation,
            text="▣  Дальнобой",
            command=self.show_trucking,
        )

        tools_label = ctk.CTkLabel(
            navigation,
            text="ИНСТРУМЕНТЫ",
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(
                size=11,
                weight="bold",
            ),
        )
        tools_label.pack(
            anchor="w",
            padx=10,
            pady=(24, 8),
        )

        self.scanner_button = self.create_nav_button(
            navigation,
            text="◎  Сканер GTA5RP",
            command=self.show_scanner,
        )

        self.search_button = self.create_nav_button(
            navigation,
            text="⌕  Найти GTA5RP",
            command=self.find_game_window,
        )

        self.settings_button = self.create_nav_button(
            navigation,
            text="⚙  Настройки",
            command=self.show_settings,
        )

    def create_nav_button(
        self,
        master,
        text,
        command,
    ):
        button = ctk.CTkButton(
            master,
            text=text,
            height=44,
            corner_radius=BUTTON_CORNER_RADIUS,
            fg_color="transparent",
            hover_color=CARD_HOVER,
            text_color=TEXT_MUTED,
            anchor="w",
            font=ctk.CTkFont(
                size=14,
                weight="bold",
            ),
            command=lambda: self.run_navigation(
                button,
                command,
            ),
        )
        button.pack(
            fill="x",
            pady=4,
        )

        self.nav_buttons.append(button)

        return button

    def create_sidebar_footer(self):
        footer = ctk.CTkFrame(
            self.sidebar,
            fg_color="transparent",
        )
        footer.pack(
            side="bottom",
            fill="x",
            padx=14,
            pady=18,
        )

        ctk.CTkFrame(
            footer,
            height=1,
            fg_color=BORDER,
        ).pack(
            fill="x",
            padx=4,
            pady=(0, 14),
        )

        ctk.CTkLabel(
            footer,
            text="Milton Manager PRO",
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=11),
        ).pack(
            anchor="w",
            padx=10,
            pady=(0, 8),
        )

        ctk.CTkButton(
            footer,
            text="⏻  Выход",
            height=42,
            corner_radius=BUTTON_CORNER_RADIUS,
            fg_color="transparent",
            hover_color="#48282D",
            border_width=1,
            border_color=ERROR,
            text_color=ERROR,
            anchor="w",
            font=ctk.CTkFont(
                size=14,
                weight="bold",
            ),
            command=self.destroy,
        ).pack(fill="x")

    def run_navigation(
        self,
        button,
        command,
    ):
        self.set_active_button(button)
        command()

    def set_active_button(self, selected_button):
        for button in self.nav_buttons:
            button.configure(
                fg_color="transparent",
                text_color=TEXT_MUTED,
            )

        selected_button.configure(
            fg_color=PRIMARY,
            text_color=TEXT,
        )

        self.active_button = selected_button

    def clear_content(self):
        for widget in self.content.winfo_children():
            if widget is getattr(self, "scanner_page", None):
                # Не уничтожаем сканер: его after-цикл должен продолжать
                # работать в фоне на Главной, в Истории и Аналитике.
                widget.pack_forget()
            else:
                widget.destroy()

    def refresh_visible_finance_page(self):
        """Обновляет открытую финансовую страницу после автооперации."""
        page = self.current_page
        if page is None or not page.winfo_exists():
            return
        for method_name in ("refresh_dashboard", "refresh_transactions", "refresh_analytics"):
            method = getattr(page, method_name, None)
            if callable(method):
                method()
                break

    def show_home(self):
        self.set_active_button(self.home_button)
        self.clear_content()

        dashboard = Dashboard(
            self.content,
            config=self.config,
            window_finder=self.window_finder,
            database=self.database,
        )
        dashboard.pack(
            fill="both",
            expand=True,
        )
        self.current_page = dashboard

    def show_transaction_history(self):
        self.set_active_button(self.history_button)
        self.clear_content()

        page = TransactionHistory(
            self.content,
            database=self.database,
        )
        page.pack(
            fill="both",
            expand=True,
        )
        self.current_page = page

    def show_analytics(self):
        self.set_active_button(self.analytics_button)
        self.clear_content()

        page = Analytics(
            self.content,
            database=self.database,
        )
        page.pack(
            fill="both",
            expand=True,
        )
        self.current_page = page

    def show_fishing(self):
        self.set_active_button(self.fishing_button)
        self.clear_content()

        page = FishingPage(
            self.content,
            database=self.database,
        )
        page.pack(
            fill="both",
            expand=True,
        )

    def show_trucking(self):
        self.set_active_button(self.trucking_button)
        self.clear_content()

        page = TruckingPage(
            self.content,
            database=self.database,
        )
        page.pack(
            fill="both",
            expand=True,
        )

    def show_scanner(self):
        self.set_active_button(self.scanner_button)
        self.clear_content()

        # Показываем тот же экземпляр, не создавая новый сканер и не
        # сбрасывая счётчики/наблюдение.
        self.scanner_page.pack(
            fill="both",
            expand=True,
        )
        self.scanner_page.refresh_all_statuses()
        self.current_page = self.scanner_page

    def find_game_window(self):
        self.set_active_button(self.search_button)

        window = self.window_finder.find_gta5rp()

        if window:
            found = True

            status_title = "Окно GTA5RP найдено"
            status_text = (
                f"Название окна: {window.title}\n"
                f"Позиция: X={window.left}, Y={window.top}\n"
                f"Размер: {window.width} × {window.height}"
            )

            self.logger.info(
                f"Найдено окно: {window.title}"
            )
        else:
            found = False

            status_title = "Окно GTA5RP не найдено"
            status_text = (
                "Запусти GTA5RP и войди на сервер, "
                "после чего нажми «Проверить снова»."
            )

            self.logger.warning(
                "Окно GTA5RP не найдено."
            )

        self.clear_content()

        page = self.create_page_container()

        self.create_page_header(
            page,
            title="Поиск GTA5RP",
            subtitle=(
                "Поиск активного игрового окна "
                "для работы сканера"
            ),
        )

        result_card = ctk.CTkFrame(
            page,
            fg_color=CARD,
            corner_radius=CARD_CORNER_RADIUS,
            border_width=1,
            border_color=BORDER,
        )
        result_card.pack(
            fill="x",
            padx=30,
            pady=(10, 18),
        )

        indicator_color = SUCCESS if found else WARNING
        indicator_icon = "✓" if found else "!"

        indicator = ctk.CTkFrame(
            result_card,
            width=54,
            height=54,
            corner_radius=27,
            fg_color=indicator_color,
        )
        indicator.pack(
            side="left",
            padx=22,
            pady=24,
        )
        indicator.pack_propagate(False)

        ctk.CTkLabel(
            indicator,
            text=indicator_icon,
            text_color=TEXT,
            font=ctk.CTkFont(
                size=25,
                weight="bold",
            ),
        ).pack(expand=True)

        information = ctk.CTkFrame(
            result_card,
            fg_color="transparent",
        )
        information.pack(
            side="left",
            fill="both",
            expand=True,
            pady=20,
        )

        ctk.CTkLabel(
            information,
            text=status_title,
            text_color=TEXT,
            font=ctk.CTkFont(
                size=18,
                weight="bold",
            ),
        ).pack(anchor="w")

        ctk.CTkLabel(
            information,
            text=status_text,
            text_color=TEXT_MUTED,
            justify="left",
            font=ctk.CTkFont(size=14),
        ).pack(
            anchor="w",
            pady=(7, 0),
        )

        ctk.CTkButton(
            page,
            text="⌕  Проверить снова",
            width=180,
            height=44,
            corner_radius=BUTTON_CORNER_RADIUS,
            fg_color=PRIMARY,
            hover_color=PRIMARY_HOVER,
            text_color=TEXT,
            font=ctk.CTkFont(
                size=14,
                weight="bold",
            ),
            command=self.find_game_window,
        ).pack(
            anchor="w",
            padx=30,
        )

    def destroy(self):
        scanner_page = getattr(self, "scanner_page", None)
        if scanner_page is not None:
            scanner_page.stop_monitoring(silent=True)
        super().destroy()

    def show_settings(self):
        self.set_active_button(self.settings_button)
        self.clear_content()

        page = self.create_page_container()

        self.create_page_header(
            page,
            title="Настройки",
            subtitle="Текущая конфигурация Milton Manager",
        )

        settings_card = ctk.CTkFrame(
            page,
            fg_color=CARD,
            corner_radius=CARD_CORNER_RADIUS,
            border_width=1,
            border_color=BORDER,
        )
        settings_card.pack(
            fill="x",
            padx=30,
            pady=(10, 20),
        )

        self.create_setting_row(
            settings_card,
            icon="◉",
            title="Сервер",
            value=str(
                self.config.get("server")
            ),
        )

        self.create_setting_separator(settings_card)

        resolution = (
            f"{self.config.get('screen_width')} × "
            f"{self.config.get('screen_height')}"
        )

        self.create_setting_row(
            settings_card,
            icon="▣",
            title="Разрешение экрана",
            value=resolution,
        )

        self.create_setting_separator(settings_card)

        interval = (
            f"{self.config.get('scan_interval')} секунд"
        )

        self.create_setting_row(
            settings_card,
            icon="◷",
            title="Интервал сканирования",
            value=interval,
        )

        self.create_setting_separator(settings_card)

        debug_value = (
            "Включён"
            if self.config.get("debug")
            else "Выключен"
        )

        self.create_setting_row(
            settings_card,
            icon="⚙",
            title="Режим отладки",
            value=debug_value,
        )

        ctk.CTkLabel(
            page,
            text=(
                "Редактирование настроек добавим "
                "отдельным следующим этапом."
            ),
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=13),
        ).pack(
            anchor="w",
            padx=32,
        )

    def create_page_container(self):
        page = ctk.CTkFrame(
            self.content,
            fg_color=BACKGROUND,
            corner_radius=0,
        )
        page.pack(
            fill="both",
            expand=True,
        )

        return page

    def create_page_header(
        self,
        master,
        title,
        subtitle,
    ):
        header = ctk.CTkFrame(
            master,
            fg_color="transparent",
        )
        header.pack(
            fill="x",
            padx=30,
            pady=(28, 20),
        )

        ctk.CTkLabel(
            header,
            text=title,
            text_color=TEXT,
            font=ctk.CTkFont(
                size=28,
                weight="bold",
            ),
        ).pack(anchor="w")

        ctk.CTkLabel(
            header,
            text=subtitle,
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=14),
        ).pack(
            anchor="w",
            pady=(4, 0),
        )

    def create_setting_row(
        self,
        master,
        icon,
        title,
        value,
    ):
        row = ctk.CTkFrame(
            master,
            fg_color="transparent",
        )
        row.pack(
            fill="x",
            padx=22,
            pady=17,
        )

        icon_frame = ctk.CTkFrame(
            row,
            width=42,
            height=42,
            corner_radius=10,
            fg_color=BACKGROUND,
        )
        icon_frame.pack(side="left")
        icon_frame.pack_propagate(False)

        ctk.CTkLabel(
            icon_frame,
            text=icon,
            text_color=PRIMARY,
            font=ctk.CTkFont(
                size=19,
                weight="bold",
            ),
        ).pack(expand=True)

        text_frame = ctk.CTkFrame(
            row,
            fg_color="transparent",
        )
        text_frame.pack(
            side="left",
            fill="x",
            expand=True,
            padx=(14, 0),
        )

        ctk.CTkLabel(
            text_frame,
            text=title,
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=12),
        ).pack(anchor="w")

        ctk.CTkLabel(
            text_frame,
            text=value,
            text_color=TEXT,
            font=ctk.CTkFont(
                size=15,
                weight="bold",
            ),
        ).pack(
            anchor="w",
            pady=(2, 0),
        )

    @staticmethod
    def create_setting_separator(master):
        ctk.CTkFrame(
            master,
            height=1,
            fg_color=BORDER,
        ).pack(
            fill="x",
            padx=22,
        )


def run_app():
    app = MiltonManagerApp()
    app.mainloop()