import customtkinter as ctk

from src.ui.theme import (
    CARD,
    TEXT,
    TEXT_MUTED,
    SUCCESS,
    CARD_CORNER_RADIUS,
)


class DashboardCard(ctk.CTkFrame):
    def __init__(
        self,
        master,
        title,
        value,
        status_color=SUCCESS,
        width=250,
        height=140,
    ):
        super().__init__(
            master,
            fg_color=CARD,
            corner_radius=CARD_CORNER_RADIUS,
            width=width,
            height=height,
        )

        self.pack_propagate(False)

        self.title = ctk.CTkLabel(
            self,
            text=title,
            text_color=TEXT_MUTED,
            font=("Segoe UI", 16),
        )

        self.title.pack(anchor="nw", padx=18, pady=(15, 5))

        self.value = ctk.CTkLabel(
            self,
            text=value,
            text_color=TEXT,
            font=("Segoe UI", 28, "bold"),
        )

        self.value.pack(anchor="w", padx=18)

        self.status = ctk.CTkFrame(
            self,
            width=12,
            height=12,
            fg_color=status_color,
            corner_radius=50,
        )

        self.status.place(relx=0.92, rely=0.12)

    def set_value(self, value):
        self.value.configure(text=value)

    def set_status_color(self, color):
        self.status.configure(fg_color=color)