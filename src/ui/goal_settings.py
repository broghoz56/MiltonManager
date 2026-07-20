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


class GoalSettingsWindow(ModalOverlay):
    """Модальное окно изменения финансовой цели."""

    def __init__(self, master, database, on_save=None):
        super().__init__(
            master=master,
            width=500,
            height=480,
        )

        self.database = database
        self.on_save = on_save

        self.create_header()
        self.create_form()

        self.after(100, self.goal_entry.focus_set)

    def create_header(self):
        ctk.CTkLabel(
            self.content,
            text="🎯 Финансовая цель",
            text_color=TEXT,
            font=ctk.CTkFont(
                size=24,
                weight="bold",
            ),
        ).pack(
            anchor="w",
            padx=25,
            pady=(20, 5),
        )

        ctk.CTkLabel(
            self.content,
            text="Укажи сумму, которую хочешь накопить",
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=13),
        ).pack(
            anchor="w",
            padx=25,
            pady=(0, 16),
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

        ctk.CTkLabel(
            form,
            text="Сумма цели",
            text_color=TEXT,
            font=ctk.CTkFont(
                size=13,
                weight="bold",
            ),
        ).pack(
            anchor="w",
            padx=22,
            pady=(18, 6),
        )

        current_goal = self.database.get_setting(
            "financial_goal",
            "15000000",
        )

        self.goal_entry = ctk.CTkEntry(
            form,
            height=44,
            corner_radius=BUTTON_CORNER_RADIUS,
            fg_color=BACKGROUND,
            border_color=BORDER,
            text_color=TEXT,
            placeholder_text="Например: 15 000 000",
            placeholder_text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=15),
        )
        self.goal_entry.pack(
            fill="x",
            padx=22,
        )
        self.goal_entry.insert(
            0,
            self.format_input_value(current_goal),
        )

        preview = ctk.CTkFrame(
            form,
            fg_color=BACKGROUND,
            corner_radius=10,
            border_width=1,
            border_color=BORDER,
            height=82,
        )
        preview.pack(
            fill="x",
            padx=22,
            pady=(18, 8),
        )
        preview.pack_propagate(False)

        ctk.CTkLabel(
            preview,
            text="Текущая цель",
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=12),
        ).pack(
            anchor="w",
            padx=16,
            pady=(11, 1),
        )

        self.preview_label = ctk.CTkLabel(
            preview,
            text=self.format_money(current_goal),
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
            pady=(14, 22),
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
            text="Сохранить цель",
            height=46,
            corner_radius=BUTTON_CORNER_RADIUS,
            fg_color=PRIMARY,
            hover_color=PRIMARY_HOVER,
            text_color=TEXT,
            font=ctk.CTkFont(
                size=14,
                weight="bold",
            ),
            command=self.save_goal,
        ).pack(
            side="left",
            fill="x",
            expand=True,
            padx=(7, 0),
        )

        self.goal_entry.bind(
            "<KeyRelease>",
            self.update_preview,
        )
        self.goal_entry.bind(
            "<Return>",
            lambda _event: self.save_goal(),
        )

    def update_preview(self, _event=None):
        value = self.parse_goal(
            self.goal_entry.get(),
            default=0,
        )

        self.preview_label.configure(
            text=self.format_money(value),
            text_color=SUCCESS if value > 0 else PRIMARY,
        )

        if self.error_label.cget("text"):
            self.error_label.configure(text="")

    def save_goal(self):
        self.error_label.configure(text="")

        try:
            goal = self.parse_goal(
                self.goal_entry.get()
            )

            if goal <= 0:
                raise ValueError(
                    "Цель должна быть больше нуля."
                )

            self.database.set_setting(
                "financial_goal",
                goal,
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
                    "Не удалось сохранить финансовую цель.\n\n"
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
            title="Цель обновлена",
            message="Финансовая цель успешно сохранена.",
            toast_type="success",
            duration=2400,
        )

    @staticmethod
    def parse_goal(value, default=None):
        cleaned = (
            str(value)
            .replace(" ", "")
            .replace("$", "")
            .replace(",", ".")
            .strip()
        )

        if not cleaned:
            if default is not None:
                return default

            raise ValueError(
                "Введите сумму финансовой цели."
            )

        try:
            return float(cleaned)
        except ValueError as error:
            raise ValueError(
                "Введите корректную сумму."
            ) from error

    @staticmethod
    def format_input_value(value):
        try:
            number = float(value)
            return f"{number:,.0f}".replace(",", " ")
        except (TypeError, ValueError):
            return ""

    @staticmethod
    def format_money(value):
        try:
            number = float(value)
        except (TypeError, ValueError):
            number = 0

        return f"{number:,.0f} $".replace(",", " ")