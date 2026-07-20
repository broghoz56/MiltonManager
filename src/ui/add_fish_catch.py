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


class AddFishCatchWindow(ModalOverlay):
    """Модальное окно добавления нового улова."""

    FISH_TYPES = [
        "Тунец",
        "Лосось",
        "Марлин",
        "Акула",
        "Скат",
        "Окунь",
        "Фугу",
        "Меч-рыба",
        "Другая рыба",
    ]

    def __init__(self, master, database, on_save=None):
        super().__init__(
            master=master,
            width=500,
            height=650,
        )

        self.database = database
        self.on_save = on_save

        self.create_header()
        self.create_form()
        self.bind_events()

        self.after(100, self.quantity_entry.focus_set)

    def create_header(self):
        ctk.CTkLabel(
            self.content,
            text="🎣 Новый улов",
            text_color=TEXT,
            font=ctk.CTkFont(
                size=24,
                weight="bold",
            ),
        ).pack(
            anchor="w",
            padx=25,
            pady=(18, 4),
        )

        ctk.CTkLabel(
            self.content,
            text="Добавь проданную рыбу и сумму заработка",
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=13),
        ).pack(
            anchor="w",
            padx=25,
            pady=(0, 14),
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
            fill="x",
            padx=20,
            pady=(0, 18),
        )

        self.create_label(
            form,
            "Вид рыбы",
            pady=(16, 6),
        )

        self.fish_name_combo = ctk.CTkComboBox(
            form,
            values=self.FISH_TYPES,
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
        self.fish_name_combo.pack(
            fill="x",
            padx=22,
        )
        self.fish_name_combo.set("Тунец")

        self.create_label(
            form,
            "Количество",
            pady=(12, 6),
        )

        self.quantity_entry = self.create_entry(
            form,
            placeholder="Например: 25",
        )

        self.create_label(
            form,
            "Цена за одну рыбу",
            pady=(12, 6),
        )

        self.price_entry = self.create_entry(
            form,
            placeholder="Например: 7200",
        )

        preview_card = ctk.CTkFrame(
            form,
            fg_color=BACKGROUND,
            corner_radius=10,
            border_width=1,
            border_color=BORDER,
            height=78,
        )
        preview_card.pack(
            fill="x",
            padx=22,
            pady=(16, 6),
        )
        preview_card.pack_propagate(False)

        ctk.CTkLabel(
            preview_card,
            text="Расчётный доход",
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=12),
        ).pack(
            anchor="w",
            padx=16,
            pady=(10, 1),
        )

        self.total_label = ctk.CTkLabel(
            preview_card,
            text="0 $",
            text_color=PRIMARY,
            font=ctk.CTkFont(
                size=22,
                weight="bold",
            ),
        )
        self.total_label.pack(
            anchor="w",
            padx=16,
        )

        self.error_label = ctk.CTkLabel(
            form,
            text="",
            text_color=ERROR,
            font=ctk.CTkFont(size=12),
            anchor="w",
            justify="left",
            height=22,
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
            pady=(8, 18),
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
            text="Сохранить улов",
            height=46,
            corner_radius=BUTTON_CORNER_RADIUS,
            fg_color=PRIMARY,
            hover_color=PRIMARY_HOVER,
            text_color=TEXT,
            font=ctk.CTkFont(
                size=14,
                weight="bold",
            ),
            command=self.save_catch,
        ).pack(
            side="left",
            fill="x",
            expand=True,
            padx=(7, 0),
        )

    def create_label(self, master, text, pady=(12, 6)):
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

    def bind_events(self):
        self.quantity_entry.bind(
            "<KeyRelease>",
            self.update_total,
        )
        self.price_entry.bind(
            "<KeyRelease>",
            self.update_total,
        )
        self.quantity_entry.bind(
            "<Return>",
            lambda _event: self.save_catch(),
        )
        self.price_entry.bind(
            "<Return>",
            lambda _event: self.save_catch(),
        )

    def update_total(self, _event=None):
        quantity = self.parse_quantity(
            self.quantity_entry.get(),
            default=0,
        )
        price = self.parse_price(
            self.price_entry.get(),
            default=0,
        )

        total = quantity * price

        self.total_label.configure(
            text=self.format_money(total),
            text_color=SUCCESS if total > 0 else PRIMARY,
        )

        if self.error_label.cget("text"):
            self.error_label.configure(text="")

    def save_catch(self):
        self.error_label.configure(text="")

        try:
            fish_name = self.fish_name_combo.get().strip()
            quantity = self.parse_quantity(
                self.quantity_entry.get()
            )
            price = self.parse_price(
                self.price_entry.get()
            )

            if not fish_name:
                raise ValueError(
                    "Выберите вид рыбы."
                )

            if quantity <= 0:
                raise ValueError(
                    "Количество должно быть больше нуля."
                )

            if price <= 0:
                raise ValueError(
                    "Цена должна быть больше нуля."
                )

            self.database.add_fish_catch(
                fish_name=fish_name,
                quantity=quantity,
                price=price,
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
                    "Не удалось сохранить улов.\n\n"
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
            title="Улов сохранён",
            message="Доход добавлен в историю операций.",
            toast_type="success",
            duration=2600,
        )

    @staticmethod
    def parse_quantity(value, default=None):
        cleaned_value = (
            str(value)
            .strip()
            .replace(" ", "")
        )

        if not cleaned_value:
            if default is not None:
                return default

            raise ValueError(
                "Введите количество рыбы."
            )

        try:
            return int(cleaned_value)
        except ValueError as error:
            raise ValueError(
                "Количество должно быть целым числом."
            ) from error

    @staticmethod
    def parse_price(value, default=None):
        cleaned_value = (
            str(value)
            .strip()
            .replace(" ", "")
            .replace(",", ".")
        )

        if not cleaned_value:
            if default is not None:
                return default

            raise ValueError(
                "Введите цену за одну рыбу."
            )

        try:
            return float(cleaned_value)
        except ValueError as error:
            raise ValueError(
                "Цена должна содержать только цифры."
            ) from error

    @staticmethod
    def format_money(value):
        try:
            number = float(value)
        except (TypeError, ValueError):
            number = 0

        return f"{number:,.0f} $".replace(",", " ")