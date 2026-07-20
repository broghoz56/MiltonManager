import customtkinter as ctk

from src.ui.theme import (
    CARD,
    CARD_HOVER,
    TEXT,
    TEXT_MUTED,
    SUCCESS,
    WARNING,
    ERROR,
    BORDER,
    BUTTON_CORNER_RADIUS,
)


class RouteCard(ctk.CTkFrame):
    """Компактная карточка одного рейса."""

    def __init__(self, master, route, on_delete):
        super().__init__(
            master,
            fg_color=CARD,
            corner_radius=12,
            border_width=1,
            border_color=BORDER,
            height=104,
        )

        self.pack_propagate(False)

        self.on_delete = on_delete
        self.route_id = route[0]
        self.route_name = route[1]
        self.distance = route[2]
        self.income = route[3]
        self.fuel_cost = route[4]
        self.profit = route[5]
        self.created_at = route[6]

        self.create_layout()
        self.bind_hover_events()

    def create_layout(self):
        accent_color = SUCCESS if self.to_number(self.profit) >= 0 else ERROR

        accent = ctk.CTkFrame(
            self,
            width=4,
            fg_color=accent_color,
            corner_radius=4,
        )
        accent.pack(
            side="left",
            fill="y",
            padx=(0, 14),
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
            padx=(0, 14),
            pady=12,
        )

        content.grid_columnconfigure(0, weight=3, minsize=220)
        content.grid_columnconfigure(1, weight=1, minsize=95)
        content.grid_columnconfigure(2, weight=1, minsize=95)
        content.grid_columnconfigure(3, weight=1, minsize=95)
        content.grid_columnconfigure(4, weight=0, minsize=100)

        route_info = ctk.CTkFrame(
            content,
            fg_color="transparent",
        )
        route_info.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=(0, 14),
        )

        ctk.CTkLabel(
            route_info,
            text=f"🚛  {self.route_name}",
            text_color=TEXT,
            font=ctk.CTkFont(
                size=16,
                weight="bold",
            ),
            anchor="w",
        ).pack(
            anchor="w",
            pady=(4, 7),
        )

        meta = ctk.CTkFrame(
            route_info,
            fg_color="transparent",
        )
        meta.pack(anchor="w")

        ctk.CTkLabel(
            meta,
            text=f"📅 {self.format_date(self.created_at)}",
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=12),
        ).pack(side="left")

        ctk.CTkLabel(
            meta,
            text=f"🛣 {self.format_distance(self.distance)}",
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=12),
        ).pack(
            side="left",
            padx=(16, 0),
        )

        self.create_value_block(
            content,
            column=1,
            title="Доход",
            value=self.format_money(self.income),
            value_color=SUCCESS,
        )

        self.create_value_block(
            content,
            column=2,
            title="Топливо",
            value=self.format_money(self.fuel_cost),
            value_color=WARNING,
        )

        self.create_value_block(
            content,
            column=3,
            title="Прибыль",
            value=self.format_money(self.profit),
            value_color=accent_color,
        )

        ctk.CTkButton(
            content,
            text="Удалить",
            width=92,
            height=36,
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
            command=self.delete_route,
        ).grid(
            row=0,
            column=4,
            sticky="e",
            padx=(10, 0),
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
            padx=8,
        )

        ctk.CTkLabel(
            block,
            text=title,
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=12),
            anchor="w",
        ).pack(
            anchor="w",
            pady=(7, 2),
        )

        ctk.CTkLabel(
            block,
            text=value,
            text_color=value_color,
            font=ctk.CTkFont(
                size=15,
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

    def delete_route(self):
        if self.on_delete:
            self.on_delete(self.route_id)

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

    @classmethod
    def format_distance(cls, value):
        number = cls.to_number(value)
        return f"{number:,.0f} км".replace(",", " ")

    @staticmethod
    def format_date(value):
        try:
            clean_value = str(value).split(" ")[0]
            year, month, day = clean_value.split("-")
            return f"{day}.{month}.{year}"
        except (ValueError, AttributeError):
            return str(value)