import customtkinter as ctk

from src.ui.theme import (
    BACKGROUND,
    CARD,
    CARD_HOVER,
    TEXT,
    TEXT_MUTED,
    SUCCESS,
    ERROR,
    WARNING,
    PRIMARY,
    BORDER,
    CARD_CORNER_RADIUS,
    BUTTON_CORNER_RADIUS,
)


class TransactionHistory(ctk.CTkFrame):
    """Страница истории доходов и расходов."""

    DATE_WIDTH = 90
    CATEGORY_WIDTH = 120
    TYPE_WIDTH = 80
    AMOUNT_WIDTH = 115
    ACTION_WIDTH = 105
    MAX_DESCRIPTION_LENGTH = 24

    def __init__(self, master, database, on_data_changed=None):
        super().__init__(
            master,
            fg_color=BACKGROUND,
            corner_radius=0,
        )

        self.database = database
        self.on_data_changed = on_data_changed

        self.create_widgets()
        self.refresh_transactions()

    def create_widgets(self):
        self.create_header()
        self.create_summary_section()
        self.create_table_section()

    def create_header(self):
        header = ctk.CTkFrame(
            self,
            fg_color="transparent",
        )
        header.pack(
            fill="x",
            padx=30,
            pady=(25, 15),
        )

        ctk.CTkLabel(
            header,
            text="История операций",
            text_color=TEXT,
            font=ctk.CTkFont(
                size=28,
                weight="bold",
            ),
        ).pack(side="left")

        ctk.CTkButton(
            header,
            text="Обновить",
            width=120,
            height=38,
            corner_radius=BUTTON_CORNER_RADIUS,
            fg_color=PRIMARY,
            hover_color="#246BCE",
            text_color=TEXT,
            font=ctk.CTkFont(
                size=13,
                weight="bold",
            ),
            command=self.refresh_transactions,
        ).pack(side="right")

    def create_summary_section(self):
        summary_frame = ctk.CTkFrame(
            self,
            fg_color="transparent",
        )
        summary_frame.pack(
            fill="x",
            padx=30,
            pady=(0, 15),
        )

        summary_frame.grid_columnconfigure(0, weight=1)
        summary_frame.grid_columnconfigure(1, weight=1)
        summary_frame.grid_columnconfigure(2, weight=1)

        self.income_value = self.create_summary_card(
            summary_frame,
            column=0,
            title="Доходы",
            value_color=SUCCESS,
            padx=(0, 7),
        )

        self.expense_value = self.create_summary_card(
            summary_frame,
            column=1,
            title="Расходы",
            value_color=ERROR,
            padx=7,
        )

        self.balance_value = self.create_summary_card(
            summary_frame,
            column=2,
            title="Баланс",
            value_color=PRIMARY,
            padx=(7, 0),
        )

    def create_summary_card(
        self,
        master,
        column,
        title,
        value_color,
        padx,
    ):
        card = ctk.CTkFrame(
            master,
            fg_color=CARD,
            corner_radius=CARD_CORNER_RADIUS,
            border_width=1,
            border_color=BORDER,
        )
        card.grid(
            row=0,
            column=column,
            sticky="ew",
            padx=padx,
        )
        ctk.CTkLabel(
            card,
            text=title,
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=14),
        ).pack(
            anchor="w",
            padx=18,
            pady=(12, 2),
        )

        value_label = ctk.CTkLabel(
            card,
            text="$0",
            text_color=value_color,
            font=ctk.CTkFont(
                size=19,
                weight="bold",
            ),
        )
        value_label.pack(
            anchor="w",
            padx=18,
            pady=(0, 12),
        )

        return value_label

    def create_table_section(self):
        table_container = ctk.CTkFrame(
            self,
            fg_color=CARD,
            corner_radius=CARD_CORNER_RADIUS,
            border_width=1,
            border_color=BORDER,
        )
        table_container.pack(
            fill="both",
            expand=True,
            padx=30,
            pady=(0, 25),
        )

        table_header = ctk.CTkFrame(
            table_container,
            fg_color="transparent",
            height=48,
        )
        table_header.pack(
            fill="x",
            padx=12,
            pady=(10, 0),
        )
        table_header.pack_propagate(False)

        self.configure_table_columns(table_header)
        self.create_table_header_labels(table_header)

        ctk.CTkFrame(
            table_container,
            height=1,
            fg_color=BORDER,
        ).pack(
            fill="x",
            padx=15,
        )

        self.transactions_frame = ctk.CTkScrollableFrame(
            table_container,
            fg_color="transparent",
            corner_radius=0,
            scrollbar_button_color="#4B5563",
            scrollbar_button_hover_color="#64748B",
        )
        self.transactions_frame.pack(
            fill="both",
            expand=True,
            padx=(10, 6),
            pady=(5, 10),
        )

    def configure_table_columns(self, frame):
        frame.grid_columnconfigure(
            0,
            weight=0,
            minsize=self.DATE_WIDTH,
        )
        frame.grid_columnconfigure(
            1,
            weight=0,
            minsize=self.CATEGORY_WIDTH,
        )
        frame.grid_columnconfigure(
            2,
            weight=0,
            minsize=self.TYPE_WIDTH,
        )
        frame.grid_columnconfigure(
            3,
            weight=0,
            minsize=self.AMOUNT_WIDTH,
        )
        frame.grid_columnconfigure(
            4,
            weight=1,
            minsize=150,
        )
        frame.grid_columnconfigure(
            5,
            weight=0,
            minsize=self.ACTION_WIDTH,
        )

    def create_table_header_labels(self, master):
        headers = (
            ("Дата", 0),
            ("Категория", 1),
            ("Тип", 2),
            ("Сумма", 3),
            ("Описание", 4),
            ("Действие", 5),
        )

        for text, column in headers:
            ctk.CTkLabel(
                master,
                text=text,
                text_color=TEXT_MUTED,
                font=ctk.CTkFont(
                    size=13,
                    weight="bold",
                ),
                anchor="w",
            ).grid(
                row=0,
                column=column,
                sticky="ew",
                padx=7,
                pady=12,
            )

    def refresh_transactions(self):
        for widget in self.transactions_frame.winfo_children():
            widget.destroy()

        try:
            transactions = self.database.get_all_transactions()
            total_income = self.database.get_total_income()
            total_expenses = self.database.get_total_expenses()
            balance = self.database.get_balance()
        except Exception as error:
            self.show_error_state(
                f"Не удалось загрузить операции:\n{error}"
            )
            return

        self.income_value.configure(
            text=self.format_money(total_income)
        )
        self.expense_value.configure(
            text=self.format_money(total_expenses)
        )
        self.balance_value.configure(
            text=self.format_money(balance),
            text_color=SUCCESS if self.to_number(balance) >= 0 else ERROR,
        )

        if not transactions:
            self.show_empty_state()
            return

        for index, transaction in enumerate(transactions):
            self.create_transaction_row(
                transaction,
                index=index,
            )

    def create_transaction_row(self, transaction, index):
        try:
            (
                transaction_id,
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

        row_color = (
            "transparent"
            if index % 2 == 0
            else "#202733"
        )

        row = ctk.CTkFrame(
            self.transactions_frame,
            fg_color=row_color,
            corner_radius=8,
            height=52,
        )
        row.pack(
            fill="x",
            pady=2,
        )
        row.pack_propagate(False)

        self.configure_table_columns(row)

        formatted_date = self.format_date(created_at)

        if transaction_type == "income":
            type_text = "Доход"
            amount_text = f"+{self.format_money(amount)}"
            amount_color = SUCCESS
        elif transaction_type == "transfer":
            type_text = "Перевод"
            amount_text = self.format_money(amount)
            amount_color = WARNING
        else:
            type_text = "Расход"
            amount_text = f"-{self.format_money(amount)}"
            amount_color = ERROR

        source_label = "Авто" if source == "auto" else "Вручную"
        description_text = self.shorten_text(
            f"[{source_label}] {description or 'Без описания'}",
            self.MAX_DESCRIPTION_LENGTH,
        )

        self.create_row_label(
            row,
            formatted_date,
            column=0,
        )
        self.create_row_label(
            row,
            category,
            column=1,
        )
        self.create_row_label(
            row,
            type_text,
            column=2,
        )
        self.create_row_label(
            row,
            amount_text,
            column=3,
            text_color=amount_color,
        )
        self.create_row_label(
            row,
            description_text,
            column=4,
            text_color=TEXT_MUTED,
        )

        delete_button = ctk.CTkButton(
            row,
            text="Удалить",
            width=95,
            height=34,
            corner_radius=BUTTON_CORNER_RADIUS,
            fg_color=ERROR,
            hover_color="#C0392B",
            text_color=TEXT,
            font=ctk.CTkFont(
                size=12,
                weight="bold",
            ),
            command=lambda current_id=transaction_id: (
                self.delete_transaction(current_id)
            ),
        )
        delete_button.grid(
            row=0,
            column=5,
            sticky="e",
            padx=(5, 7),
            pady=9,
        )

    def create_row_label(
        self,
        master,
        text,
        column,
        text_color=TEXT,
    ):
        ctk.CTkLabel(
            master,
            text=str(text),
            text_color=text_color,
            font=ctk.CTkFont(size=13),
            anchor="w",
        ).grid(
            row=0,
            column=column,
            sticky="ew",
            padx=7,
            pady=10,
        )

    def show_empty_state(self):
        ctk.CTkLabel(
            self.transactions_frame,
            text=(
                "Операций пока нет.\n"
                "Добавь первую операцию на главной странице."
            ),
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=16),
            justify="center",
        ).pack(
            expand=True,
            pady=60,
        )

    def show_error_state(self, message):
        ctk.CTkLabel(
            self.transactions_frame,
            text=message,
            text_color=ERROR,
            font=ctk.CTkFont(size=15),
            justify="center",
        ).pack(
            expand=True,
            pady=60,
        )

    def delete_transaction(self, transaction_id):
        try:
            self.database.delete_transaction(transaction_id)
        except Exception as error:
            self.show_error_state(
                f"Не удалось удалить операцию:\n{error}"
            )
            return

        self.refresh_transactions()

        if self.on_data_changed:
            self.on_data_changed()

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
        number = cls.to_number(value)
        return f"${number:,.0f}".replace(",", " ")

    @staticmethod
    def format_date(date_value):
        try:
            clean_date = str(date_value).split(" ")[0]
            year, month, day = clean_date.split("-")
            return f"{day}.{month}.{year}"
        except (AttributeError, ValueError):
            return str(date_value)