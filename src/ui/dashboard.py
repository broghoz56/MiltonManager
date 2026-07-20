import customtkinter as ctk

from src.ui.goal_settings import GoalSettingsWindow
from src.ui.add_transaction import AddTransactionWindow
from src.ui.theme import (
    BACKGROUND,
    CARD,
    CARD_HOVER,
    TEXT,
    TEXT_MUTED,
    SUCCESS,
    WARNING,
    ERROR,
    PRIMARY,
    PRIMARY_HOVER,
    BORDER,
    CARD_CORNER_RADIUS,
    BUTTON_CORNER_RADIUS,
)


class Dashboard(ctk.CTkFrame):
    """Главная панель Milton Manager."""

    def __init__(
        self,
        master,
        config,
        window_finder,
        database,
    ):
        super().__init__(
            master,
            fg_color=BACKGROUND,
            corner_radius=0,
        )

        self.config = config
        self.window_finder = window_finder
        self.database = database

        self.create_header()
        self.create_summary_cards()
        self.create_action_bar()
        self.create_goal_section()
        self.create_recent_operations()

        self.refresh_dashboard()

    def create_header(self):
        header = ctk.CTkFrame(
            self,
            fg_color="transparent",
        )
        header.pack(
            fill="x",
            padx=30,
            pady=(24, 14),
        )

        title_frame = ctk.CTkFrame(
            header,
            fg_color="transparent",
        )
        title_frame.pack(side="left")

        ctk.CTkLabel(
            title_frame,
            text="Главная панель",
            text_color=TEXT,
            font=ctk.CTkFont(
                size=29,
                weight="bold",
            ),
        ).pack(anchor="w")

        ctk.CTkLabel(
            title_frame,
            text="Сводка по финансам и активности Milton Manager",
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=14),
        ).pack(
            anchor="w",
            pady=(3, 0),
        )

        self.status_label = ctk.CTkLabel(
            header,
            text="● Обновление",
            text_color=PRIMARY,
            font=ctk.CTkFont(
                size=13,
                weight="bold",
            ),
        )
        self.status_label.pack(side="right")

    def create_summary_cards(self):
        cards = ctk.CTkFrame(
            self,
            fg_color="transparent",
        )
        cards.pack(
            fill="x",
            padx=30,
            pady=(0, 14),
        )

        for column in range(4):
            cards.grid_columnconfigure(column, weight=1)

        self.game_value = self.create_summary_card(
            cards,
            column=0,
            title="GTA5RP",
            icon="◉",
            value_color=SUCCESS,
            padx=(0, 6),
        )

        self.balance_value = self.create_summary_card(
            cards,
            column=1,
            title="Общий баланс",
            icon="$",
            value_color=PRIMARY,
            padx=6,
        )

        self.income_value = self.create_summary_card(
            cards,
            column=2,
            title="Доход сегодня",
            icon="↗",
            value_color=SUCCESS,
            padx=6,
        )

        self.profit_value = self.create_summary_card(
            cards,
            column=3,
            title="Прибыль сегодня",
            icon="✓",
            value_color=SUCCESS,
            padx=(6, 0),
        )

        secondary = ctk.CTkFrame(
            self,
            fg_color="transparent",
        )
        secondary.pack(
            fill="x",
            padx=30,
            pady=(0, 12),
        )

        for column in range(3):
            secondary.grid_columnconfigure(column, weight=1)

        self.server_value = self.create_compact_card(
            secondary,
            column=0,
            title="Сервер",
            icon="M",
            padx=(0, 7),
        )

        self.expenses_value = self.create_compact_card(
            secondary,
            column=1,
            title="Расходы сегодня",
            icon="↘",
            padx=7,
            value_color=WARNING,
        )

        self.operations_value = self.create_compact_card(
            secondary,
            column=2,
            title="Всего операций",
            icon="≡",
            padx=(7, 0),
        )

    def create_summary_card(
        self,
        master,
        column,
        title,
        icon,
        value_color,
        padx,
    ):
        card = ctk.CTkFrame(
            master,
            fg_color=CARD,
            corner_radius=CARD_CORNER_RADIUS,
            border_width=1,
            border_color=BORDER,
            height=108,
        )
        card.grid(
            row=0,
            column=column,
            sticky="ew",
            padx=padx,
        )
        card.grid_propagate(False)

        title_label = ctk.CTkLabel(
            card,
            text=title,
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=13),
        )
        title_label.place(
            x=16,
            y=10,
        )

        icon_frame = ctk.CTkFrame(
            card,
            width=30,
            height=30,
            corner_radius=8,
            fg_color=BACKGROUND,
        )
        icon_frame.place(
            relx=1.0,
            x=-16,
            y=8,
            anchor="ne",
        )
        icon_frame.pack_propagate(False)

        ctk.CTkLabel(
            icon_frame,
            text=icon,
            text_color=value_color,
            font=ctk.CTkFont(
                size=15,
                weight="bold",
            ),
        ).pack(expand=True)

        value = ctk.CTkLabel(
            card,
            text="0",
            text_color=value_color,
            font=ctk.CTkFont(
                size=22,
                weight="bold",
            ),
        )
        value.place(
            x=16,
            y=45,
        )

        return value

    def create_compact_card(
        self,
        master,
        column,
        title,
        icon,
        padx,
        value_color=TEXT,
    ):
        card = ctk.CTkFrame(
            master,
            fg_color=CARD,
            corner_radius=CARD_CORNER_RADIUS,
            border_width=1,
            border_color=BORDER,
            height=86,
        )
        card.grid(
            row=0,
            column=column,
            sticky="ew",
            padx=padx,
        )
        card.grid_propagate(False)

        icon_frame = ctk.CTkFrame(
            card,
            width=38,
            height=38,
            corner_radius=9,
            fg_color=BACKGROUND,
        )
        icon_frame.pack(
            side="left",
            padx=(14, 12),
            pady=14,
        )
        icon_frame.pack_propagate(False)

        ctk.CTkLabel(
            icon_frame,
            text=icon,
            text_color=PRIMARY,
            font=ctk.CTkFont(
                size=16,
                weight="bold",
            ),
        ).pack(expand=True)

        text_frame = ctk.CTkFrame(
            card,
            fg_color="transparent",
        )
        text_frame.pack(
            side="left",
            fill="both",
            expand=True,
            pady=12,
        )

        ctk.CTkLabel(
            text_frame,
            text=title,
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=12),
        ).pack(anchor="w")

        value = ctk.CTkLabel(
            text_frame,
            text="0",
            text_color=value_color,
            font=ctk.CTkFont(
                size=17,
                weight="bold",
            ),
        )
        value.pack(
            anchor="w",
            pady=(0, 0),
        )

        return value

    def create_action_bar(self):
        bar = ctk.CTkFrame(
            self,
            fg_color="transparent",
        )
        bar.pack(
            fill="x",
            padx=30,
            pady=(0, 12),
        )

        ctk.CTkButton(
            bar,
            text="+ Добавить операцию",
            width=180,
            height=42,
            corner_radius=BUTTON_CORNER_RADIUS,
            fg_color=PRIMARY,
            hover_color=PRIMARY_HOVER,
            text_color=TEXT,
            font=ctk.CTkFont(
                size=14,
                weight="bold",
            ),
            command=self.open_add_transaction,
        ).pack(side="left")

        ctk.CTkButton(
            bar,
            text="Обновить",
            width=120,
            height=42,
            corner_radius=BUTTON_CORNER_RADIUS,
            fg_color=CARD,
            hover_color=CARD_HOVER,
            border_width=1,
            border_color=BORDER,
            text_color=TEXT,
            command=self.refresh_dashboard,
        ).pack(
            side="left",
            padx=(10, 0),
        )

    def create_goal_section(self):
        header = ctk.CTkFrame(
            self,
            fg_color="transparent",
        )
        header.pack(
            fill="x",
            padx=30,
            pady=(2, 9),
        )

        ctk.CTkLabel(
            header,
            text="Финансовая цель",
            text_color=TEXT,
            font=ctk.CTkFont(
                size=21,
                weight="bold",
            ),
        ).pack(side="left")

        ctk.CTkLabel(
            header,
            text="Прогресс накопления",
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=12),
        ).pack(
            side="left",
            padx=(12, 0),
            pady=(4, 0),
        )

        ctk.CTkButton(
            header,
            text="Изменить цель",
            width=130,
            height=36,
            corner_radius=BUTTON_CORNER_RADIUS,
            fg_color=CARD,
            hover_color=CARD_HOVER,
            border_width=1,
            border_color=BORDER,
            text_color=TEXT,
            command=self.open_goal_settings,
        ).pack(side="right")

        goal = ctk.CTkFrame(
            self,
            fg_color=CARD,
            corner_radius=CARD_CORNER_RADIUS,
            border_width=1,
            border_color=BORDER,
            height=126,
        )
        goal.pack(
            fill="x",
            padx=30,
            pady=(0, 14),
        )
        goal.pack_propagate(False)

        top = ctk.CTkFrame(
            goal,
            fg_color="transparent",
        )
        top.pack(
            fill="x",
            padx=18,
            pady=(15, 5),
        )

        self.goal_amount_label = ctk.CTkLabel(
            top,
            text="0 $ из 0 $",
            text_color=TEXT,
            font=ctk.CTkFont(
                size=20,
                weight="bold",
            ),
        )
        self.goal_amount_label.pack(side="left")

        self.goal_percent_label = ctk.CTkLabel(
            top,
            text="0%",
            text_color=PRIMARY,
            font=ctk.CTkFont(
                size=16,
                weight="bold",
            ),
        )
        self.goal_percent_label.pack(side="right")

        self.goal_remaining_label = ctk.CTkLabel(
            goal,
            text="",
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=13),
        )
        self.goal_remaining_label.pack(
            anchor="w",
            padx=18,
            pady=(0, 9),
        )

        self.goal_progress = ctk.CTkProgressBar(
            goal,
            height=14,
            corner_radius=7,
            fg_color=BACKGROUND,
            progress_color=PRIMARY,
        )
        self.goal_progress.pack(
            fill="x",
            padx=18,
            pady=(0, 13),
        )

    def create_recent_operations(self):
        header = ctk.CTkFrame(
            self,
            fg_color="transparent",
        )
        header.pack(
            fill="x",
            padx=30,
            pady=(2, 9),
        )

        ctk.CTkLabel(
            header,
            text="Последние операции",
            text_color=TEXT,
            font=ctk.CTkFont(
                size=21,
                weight="bold",
            ),
        ).pack(side="left")

        ctk.CTkLabel(
            header,
            text="Последние 5 записей",
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=12),
        ).pack(
            side="left",
            padx=(12, 0),
            pady=(4, 0),
        )

        self.operations_frame = ctk.CTkFrame(
            self,
            fg_color=CARD,
            corner_radius=CARD_CORNER_RADIUS,
            border_width=1,
            border_color=BORDER,
        )
        self.operations_frame.pack(
            fill="both",
            expand=True,
            padx=30,
            pady=(0, 24),
        )

    def refresh_dashboard(self):
        try:
            game_window = self.window_finder.find_gta5rp()
            balance = self.database.get_balance()
            income = self.database.get_today_income()
            expenses = self.database.get_today_expenses()
            profit = self.database.get_today_profit()
            operation_count = self.database.get_transaction_count()
            transactions = self.database.get_recent_transactions(limit=5)
        except Exception as error:
            self.status_label.configure(
                text="● Ошибка",
                text_color=ERROR,
            )
            self.render_error(str(error))
            return

        self.game_value.configure(
            text="Найдено" if game_window else "Не найдено",
            text_color=SUCCESS if game_window else WARNING,
        )
        self.balance_value.configure(
            text=self.format_money(balance),
            text_color=SUCCESS if self.to_number(balance) >= 0 else ERROR,
        )
        self.income_value.configure(
            text=self.format_money(income),
        )
        self.expenses_value.configure(
            text=self.format_money(expenses),
        )
        self.profit_value.configure(
            text=self.format_money(profit),
            text_color=SUCCESS if self.to_number(profit) >= 0 else ERROR,
        )
        self.server_value.configure(
            text=str(self.config.get("server") or "Не указан"),
        )
        self.operations_value.configure(
            text=str(operation_count),
        )

        self.refresh_goal_section()
        self.refresh_recent_operations(transactions)

        self.status_label.configure(
            text="● Данные обновлены",
            text_color=SUCCESS,
        )

    def refresh_goal_section(self):
        goal_value = self.database.get_setting(
            "financial_goal",
            "15000000",
        )

        try:
            goal = float(goal_value)
        except (TypeError, ValueError):
            goal = 15000000

        balance = self.to_number(self.database.get_balance())
        progress = balance / goal if goal > 0 else 0
        progress = max(0, min(progress, 1))

        remaining = max(goal - balance, 0)
        percent = progress * 100

        self.goal_amount_label.configure(
            text=(
                f"{self.format_money(balance)} из "
                f"{self.format_money(goal)}"
            )
        )

        self.goal_remaining_label.configure(
            text=(
                f"Осталось накопить: {self.format_money(remaining)}"
                if remaining > 0
                else "Цель достигнута!"
            )
        )

        self.goal_progress.set(progress)
        self.goal_percent_label.configure(
            text=f"{percent:.1f}%",
            text_color=SUCCESS if progress >= 1 else PRIMARY,
        )

    def refresh_recent_operations(self, transactions):
        for widget in self.operations_frame.winfo_children():
            widget.destroy()

        if not transactions:
            ctk.CTkLabel(
                self.operations_frame,
                text="Операций пока нет",
                text_color=TEXT_MUTED,
                font=ctk.CTkFont(size=15),
            ).pack(
                expand=True,
                pady=30,
            )
            return

        for index, transaction in enumerate(transactions):
            self.create_operation_row(transaction, index)

    def create_operation_row(self, transaction, index):
        try:
            (
                _transaction_id,
                category,
                transaction_type,
                amount,
                description,
                created_at,
                *extra,
            ) = transaction
            source = extra[0] if extra else "manual"
        except (TypeError, ValueError):
            return

        row = ctk.CTkFrame(
            self.operations_frame,
            fg_color="transparent" if index % 2 == 0 else "#202733",
            corner_radius=8,
            height=58,
        )
        row.pack(
            fill="x",
            padx=12,
            pady=(8 if index == 0 else 2, 2),
        )
        row.pack_propagate(False)

        color = (
            SUCCESS if transaction_type == "income"
            else WARNING if transaction_type == "transfer"
            else ERROR
        )

        accent = ctk.CTkFrame(
            row,
            width=4,
            fg_color=color,
            corner_radius=4,
        )
        accent.pack(
            side="left",
            fill="y",
            pady=8,
        )

        info = ctk.CTkFrame(
            row,
            fg_color="transparent",
        )
        info.pack(
            side="left",
            fill="both",
            expand=True,
            padx=(12, 8),
            pady=8,
        )

        ctk.CTkLabel(
            info,
            text=str(category),
            text_color=TEXT,
            font=ctk.CTkFont(
                size=14,
                weight="bold",
            ),
        ).pack(anchor="w")

        operation_name = (
            "Доход" if transaction_type == "income"
            else "Перевод" if transaction_type == "transfer"
            else "Расход"
        )

        details = operation_name
        if description:
            details += f" • {self.shorten_text(description, 38)}"

        ctk.CTkLabel(
            info,
            text=details,
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=12),
        ).pack(
            anchor="w",
            pady=(0, 0),
        )

        ctk.CTkLabel(
            row,
            text=self.format_date(created_at),
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=12),
        ).pack(
            side="right",
            padx=(8, 14),
        )

        sign = "+" if transaction_type == "income" else "" if transaction_type == "transfer" else "-"

        ctk.CTkLabel(
            row,
            text=f"{sign}{self.format_money(amount)}",
            text_color=color,
            font=ctk.CTkFont(
                size=15,
                weight="bold",
            ),
        ).pack(
            side="right",
            padx=10,
        )

    def render_error(self, message):
        for widget in self.operations_frame.winfo_children():
            widget.destroy()

        ctk.CTkLabel(
            self.operations_frame,
            text=f"Не удалось обновить главную панель:\n{message}",
            text_color=ERROR,
            font=ctk.CTkFont(size=15),
            justify="center",
        ).pack(
            expand=True,
            pady=30,
        )

    def open_goal_settings(self):
        GoalSettingsWindow(
            master=self,
            database=self.database,
            on_save=self.refresh_dashboard,
        )

    def open_add_transaction(self):
        AddTransactionWindow(
            master=self,
            database=self.database,
            on_save=self.refresh_dashboard,
        )

    @staticmethod
    def shorten_text(value, max_length):
        text = str(value)
        if len(text) <= max_length:
            return text
        return text[: max_length - 3] + "..."

    @staticmethod
    def to_number(value):
        try:
            return float(value)
        except (TypeError, ValueError):
            return 0.0

    @classmethod
    def format_money(cls, value):
        return f"{cls.to_number(value):,.0f} $".replace(",", " ")

    @staticmethod
    def format_date(value):
        try:
            clean_value = str(value).split(" ")[0]
            year, month, day = clean_value.split("-")
            return f"{day}.{month}.{year}"
        except (ValueError, AttributeError):
            return str(value)