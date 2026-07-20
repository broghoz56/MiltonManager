import customtkinter as ctk

from src.ui.theme import (
    CARD,
    CARD_HOVER,
    TEXT,
    TEXT_MUTED,
    SUCCESS,
    ERROR,
    BORDER,
    BUTTON_CORNER_RADIUS,
)


class FishCard(ctk.CTkFrame):
    """Компактная карточка одного улова."""

    def __init__(self, master, catch, on_delete):
        super().__init__(
            master,
            fg_color=CARD,
            corner_radius=12,
            border_width=1,
            border_color=BORDER,
            height=88,
        )

        self.pack_propagate(False)

        self.on_delete = on_delete

        self.catch_id = catch[0]
        self.fish_name = catch[1]
        self.quantity = catch[2]
        self.price = catch[3]
        self.total = catch[4]
        self.created_at = catch[5]

        self.create_layout()
        self.bind_hover_events()

    def create_layout(self):
        accent = ctk.CTkFrame(
            self,
            width=4,
            fg_color=SUCCESS,
            corner_radius=4,
        )
        accent.pack(
            side="left",
            fill="y",
            padx=(0, 12),
            pady=2,
        )

        content = ctk.CTkFrame(
            self,
            fg_color="transparent",
        )
        content.pack(
            side="left",
            fill="both",
            expand=True,
            padx=(0, 12),
            pady=10,
        )

        content.grid_columnconfigure(0, weight=3, minsize=210)
        content.grid_columnconfigure(1, weight=1, minsize=88)
        content.grid_columnconfigure(2, weight=1, minsize=95)
        content.grid_columnconfigure(3, weight=1, minsize=105)
        content.grid_columnconfigure(4, weight=0, minsize=94)

        fish_info = ctk.CTkFrame(
            content,
            fg_color="transparent",
        )
        fish_info.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=(0, 12),
        )

        ctk.CTkLabel(
            fish_info,
            text=f"🐟  {self.fish_name}",
            text_color=TEXT,
            font=ctk.CTkFont(
                size=16,
                weight="bold",
            ),
            anchor="w",
        ).pack(
            anchor="w",
            pady=(2, 5),
        )

        ctk.CTkLabel(
            fish_info,
            text=f"📅 {self.format_date(self.created_at)}",
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=12),
        ).pack(anchor="w")

        self.create_value_block(
            content,
            column=1,
            title="Количество",
            value=f"{int(self.to_number(self.quantity))} шт.",
            value_color=TEXT,
        )

        self.create_value_block(
            content,
            column=2,
            title="Цена",
            value=self.format_money(self.price),
            value_color=TEXT_MUTED,
        )

        self.create_value_block(
            content,
            column=3,
            title="Доход",
            value=self.format_money(self.total),
            value_color=SUCCESS,
        )

        ctk.CTkButton(
            content,
            text="Удалить",
            width=88,
            height=34,
            corner_radius=BUTTON_CORNER_RADIUS,
            fg_color="transparent",
            hover_color="#48282D",
            border_width=1,
            border_color=ERROR,
            text_color=ERROR,
            font=ctk.CTkFont(
                size=12,
                weight="bold",
            ),
            command=self.delete_catch,
        ).grid(
            row=0,
            column=4,
            sticky="e",
            padx=(8, 0),
        )

    def create_value_block(
        self,
        master,
        column,
        title,
        value,
        value_color,
    ):
        block = ctk.CTkFrame(
            master,
            fg_color="transparent",
        )
        block.grid(
            row=0,
            column=column,
            sticky="nsew",
            padx=6,
        )

        ctk.CTkLabel(
            block,
            text=title,
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=11),
            anchor="w",
        ).pack(
            anchor="w",
            pady=(5, 1),
        )

        ctk.CTkLabel(
            block,
            text=value,
            text_color=value_color,
            font=ctk.CTkFont(
                size=14,
                weight="bold",
            ),
            anchor="w",
        ).pack(anchor="w")

    def bind_hover_events(self):
        self.bind_all_children(
            self,
            "<Enter>",
            self.on_enter,
        )
        self.bind_all_children(
            self,
            "<Leave>",
            self.on_leave,
        )

    def bind_all_children(
        self,
        widget,
        event_name,
        callback,
    ):
        widget.bind(
            event_name,
            callback,
            add="+",
        )

        for child in widget.winfo_children():
            self.bind_all_children(
                child,
                event_name,
                callback,
            )

    def on_enter(self, _event=None):
        self.configure(
            fg_color=CARD_HOVER,
            border_color="#4A586D",
        )

    def on_leave(self, event=None):
        if event is not None:
            pointer_x = self.winfo_pointerx()
            pointer_y = self.winfo_pointery()

            widget_x = self.winfo_rootx()
            widget_y = self.winfo_rooty()
            widget_width = self.winfo_width()
            widget_height = self.winfo_height()

            pointer_inside = (
                widget_x <= pointer_x <= widget_x + widget_width
                and widget_y <= pointer_y <= widget_y + widget_height
            )

            if pointer_inside:
                return

        self.configure(
            fg_color=CARD,
            border_color=BORDER,
        )

    def delete_catch(self):
        if self.on_delete:
            self.on_delete(self.catch_id)

    @staticmethod
    def to_number(value):
        try:
            return float(value)
        except (TypeError, ValueError):
            return 0.0

    @classmethod
    def format_money(cls, value):
        number = cls.to_number(value)
        return f"{number:,.0f} $".replace(",", " ")

    @staticmethod
    def format_date(value):
        try:
            clean_value = str(value).split(" ")[0]
            year, month, day = clean_value.split("-")
            return f"{day}.{month}.{year}"
        except (ValueError, AttributeError):
            return str(value)