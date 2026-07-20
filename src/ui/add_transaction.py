import customtkinter as ctk

from src.ui.dialogs import (
    ModalOverlay,
    show_toast,
    show_error,
)
from src.ui.theme import (
    BACKGROUND,
    CARD,
    CARD_HOVER,
    TEXT,
    TEXT_MUTED,
    SUCCESS,
    ERROR,
    PRIMARY,
    PRIMARY_HOVER,
    BORDER,
    CARD_CORNER_RADIUS,
    BUTTON_CORNER_RADIUS,
)


class AddTransactionWindow(ModalOverlay):
    """Модальное окно добавления новой операции."""

    CATEGORIES = [
        "Рыбалка",
        "Перекуп",
        "Дальнобой",
        "Бизнес",
        "Покупка",
        "Другое",
    ]

    TYPES = [
        "Доход",
        "Расход",
    ]

    def __init__(self, master, database, on_save=None):
        super().__init__(
            master=master,
            width=500,
            height=670,
        )

        self.database = database
        self.on_save = on_save

        self.create_header()
        self.create_form()

        self.after(100, self.amount_entry.focus_set)

    def create_header(self):
        ctk.CTkLabel(
            self.content,
            text="➕ Новая операция",
            text_color=TEXT,
            font=ctk.CTkFont(
                size=24,
                weight="bold",
            ),
        ).pack(
            anchor="w",
            padx=25,
            pady=(14, 4),
        )

        ctk.CTkLabel(
            self.content,
            text="Добавь доход или расход в историю операций",
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=13),
        ).pack(
            anchor="w",
            padx=25,
            pady=(0, 10),
        )

    def create_form(self):
        form = ctk.CTkFrame(
            self.content,
            fg_color=CARD,
            corner_radius=CARD_CORNER_RADIUS,
            border_width=1,
            border_color=BORDER,
        )
        form.pack(
            fill="both",
            expand=True,
            padx=20,
            pady=(0, 20),
        )

        self.create_label(
            form,
            "Категория",
            pady=(12, 4),
        )

        self.category_combo = ctk.CTkComboBox(
            form,
            values=self.CATEGORIES,
            height=42,
            corner_radius=BUTTON_CORNER_RADIUS,
            fg_color=BACKGROUND,
            border_color=BORDER,
            button_color=PRIMARY,
            button_hover_color=PRIMARY_HOVER,
            dropdown_fg_color=CARD,
            dropdown_hover_color=CARD_HOVER,
            dropdown_text_color=TEXT,
            text_color=TEXT,
            font=ctk.CTkFont(size=14),
            state="readonly",
        )
        self.category_combo.pack(
            fill="x",
            padx=22,
        )
        self.category_combo.set("Рыбалка")

        self.create_label(
            form,
            "Тип операции",
        )

        self.type_combo = ctk.CTkComboBox(
            form,
            values=self.TYPES,
            height=42,
            corner_radius=BUTTON_CORNER_RADIUS,
            fg_color=BACKGROUND,
            border_color=BORDER,
            button_color=PRIMARY,
            button_hover_color=PRIMARY_HOVER,
            dropdown_fg_color=CARD,
            dropdown_hover_color=CARD_HOVER,
            dropdown_text_color=TEXT,
            text_color=TEXT,
            font=ctk.CTkFont(size=14),
            state="readonly",
        )
        self.type_combo.pack(
            fill="x",
            padx=22,
        )
        self.type_combo.set("Доход")

        self.create_label(
            form,
            "Сумма",
        )

        self.amount_entry = self.create_entry(
            form,
            placeholder="Например: 150000",
        )

        self.create_label(
            form,
            "Описание",
        )

        self.description_entry = self.create_entry(
            form,
            placeholder="Например: продажа улова",
        )

        self.preview_card = ctk.CTkFrame(
            form,
            fg_color=BACKGROUND,
            corner_radius=10,
            border_width=1,
            border_color=BORDER,
            height=66,
        )
        self.preview_card.pack(
            fill="x",
            padx=22,
            pady=(10, 4),
        )
        self.preview_card.pack_propagate(False)

        ctk.CTkLabel(
            self.preview_card,
            text="Сумма операции",
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=12),
        ).pack(
            anchor="w",
            padx=16,
            pady=(7, 0),
        )

        self.preview_label = ctk.CTkLabel(
            self.preview_card,
            text="0 $",
            text_color=PRIMARY,
            font=ctk.CTkFont(
                size=21,
                weight="bold",
            ),
        )
        self.preview_label.pack(
            anchor="w",
            padx=16,
        )

        self.error_label = ctk.CTkLabel(
            form,
            text="",
            text_color=ERROR,
            font=ctk.CTkFont(size=12),
            anchor="w",
        )
        self.error_label.pack(
            fill="x",
            padx=22,
            pady=(2, 0),
        )

        buttons = ctk.CTkFrame(
            form,
            fg_color="transparent",
        )
        buttons.pack(
            fill="x",
            padx=22,
            pady=(8, 14),
        )

        ctk.CTkButton(
            buttons,
            text="Отмена",
            height=46,
            corner_radius=BUTTON_CORNER_RADIUS,
            fg_color=BACKGROUND,
            hover_color=CARD_HOVER,
            border_width=1,
            border_color=BORDER,
            text_color=TEXT,
            font=ctk.CTkFont(
                size=14,
                weight="bold",
            ),
            command=self.close,
        ).pack(
            side="left",
            fill="x",
            expand=True,
            padx=(0, 7),
        )

        ctk.CTkButton(
            buttons,
            text="Сохранить",
            height=46,
            corner_radius=BUTTON_CORNER_RADIUS,
            fg_color=PRIMARY,
            hover_color=PRIMARY_HOVER,
            text_color=TEXT,
            font=ctk.CTkFont(
                size=14,
                weight="bold",
            ),
            command=self.save_transaction,
        ).pack(
            side="left",
            fill="x",
            expand=True,
            padx=(7, 0),
        )

        self.amount_entry.bind(
            "<KeyRelease>",
            self.update_preview,
        )
        self.amount_entry.bind(
            "<Return>",
            lambda _event: self.save_transaction(),
        )
        self.description_entry.bind(
            "<Return>",
            lambda _event: self.save_transaction(),
        )
        self.type_combo.configure(
            command=lambda _value: self.update_preview()
        )

    def create_label(self, master, text, pady=(8, 4)):
        ctk.CTkLabel(
            master,
            text=text,
            text_color=TEXT,
            font=ctk.CTkFont(
                size=13,
                weight="bold",
            ),
        ).pack(
            anchor="w",
            padx=22,
            pady=pady,
        )

    def create_entry(self, master, placeholder):
        entry = ctk.CTkEntry(
            master,
            height=42,
            corner_radius=BUTTON_CORNER_RADIUS,
            fg_color=BACKGROUND,
            border_color=BORDER,
            text_color=TEXT,
            placeholder_text=placeholder,
            placeholder_text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=14),
        )
        entry.pack(
            fill="x",
            padx=22,
        )

        return entry

    def update_preview(self, _event=None):
        amount = self.parse_amount(
            self.amount_entry.get(),
            default=0,
        )

        is_income = self.type_combo.get() == "Доход"
        color = SUCCESS if is_income else ERROR
        sign = "+" if is_income else "-"

        self.preview_label.configure(
            text=f"{sign}{self.format_money(amount)}",
            text_color=color if amount > 0 else PRIMARY,
        )

        if self.error_label.cget("text"):
            self.error_label.configure(text="")

    def save_transaction(self):
        self.error_label.configure(text="")

        try:
            amount = self.parse_amount(
                self.amount_entry.get()
            )

            if amount <= 0:
                raise ValueError(
                    "Сумма должна быть больше нуля."
                )

            selected_type = self.type_combo.get()
            database_type = (
                "income"
                if selected_type == "Доход"
                else "expense"
            )

            self.database.add_transaction(
                category=self.category_combo.get(),
                transaction_type=database_type,
                amount=amount,
                description=self.description_entry.get().strip(),
                source="manual",
            )

        except ValueError as error:
            self.error_label.configure(
                text=str(error)
            )
            return

        except Exception as error:
            show_error(
                master=self,
                title="Ошибка сохранения",
                message=(
                    "Не удалось сохранить операцию.\n\n"
                    f"{error}"
                ),
            )
            return

        if self.on_save:
            self.on_save()

        root = self.root
        self.close()

        show_toast(
            master=root,
            title="Операция сохранена",
            message="Запись добавлена в историю операций.",
            toast_type="success",
            duration=2400,
        )

    @staticmethod
    def parse_amount(value, default=None):
        cleaned = (
            str(value)
            .strip()
            .replace(" ", "")
            .replace(",", ".")
        )

        if not cleaned:
            if default is not None:
                return default

            raise ValueError(
                "Введите сумму операции."
            )

        try:
            return float(cleaned)
        except ValueError as error:
            raise ValueError(
                "Введите корректную сумму."
            ) from error

    @staticmethod
    def format_money(value):
        try:
            number = float(value)
        except (TypeError, ValueError):
            number = 0

        return f"{number:,.0f} $".replace(",", " ")