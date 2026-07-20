import customtkinter as ctk

from src.ui.theme import (
    BACKGROUND,
    CARD,
    TEXT,
    TEXT_MUTED,
    PRIMARY,
    SUCCESS,
    WARNING,
    ERROR,
    CARD_CORNER_RADIUS,
)


class ModalOverlay(ctk.CTkFrame):
    def __init__(
        self,
        master,
        width,
        height,
        title="MILTON MANAGER",
    ):
        self.root = master.winfo_toplevel()

        active_modal = getattr(self.root, "_active_modal", None)

        if active_modal and active_modal.winfo_exists():
            active_modal.lift()
            active_modal.focus_set()
            self._cancel_creation = True
            return

        self._cancel_creation = False
        self.root._active_modal = self

        super().__init__(
            self.root,
            fg_color="#0D0F14",
            corner_radius=0,
        )

        self.place(
            x=0,
            y=0,
            relwidth=1,
            relheight=1,
        )
        self.lift()

        self.bind("<Button-1>", lambda _event: None)

        self.card = ctk.CTkFrame(
            self,
            width=width,
            height=height,
            fg_color=BACKGROUND,
            corner_radius=CARD_CORNER_RADIUS,
            border_width=1,
            border_color="#424754",
        )
        self.card.place(
            relx=0.5,
            rely=0.5,
            anchor="center",
        )
        self.card.pack_propagate(False)

        self.card.bind("<Button-1>", lambda _event: "break")

        title_bar = ctk.CTkFrame(
            self.card,
            height=44,
            fg_color="#202225",
            corner_radius=0,
        )
        title_bar.pack(
            fill="x",
            padx=10,
            pady=(10, 0),
        )
        title_bar.pack_propagate(False)

        accent = ctk.CTkFrame(
            title_bar,
            width=4,
            height=20,
            fg_color=PRIMARY,
            corner_radius=2,
        )
        accent.pack(
            side="left",
            padx=(12, 8),
        )
        accent.pack_propagate(False)

        ctk.CTkLabel(
            title_bar,
            text=title,
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(
                size=11,
                weight="bold",
            ),
        ).pack(side="left")

        ctk.CTkButton(
            title_bar,
            text="×",
            width=38,
            height=30,
            corner_radius=7,
            fg_color="transparent",
            hover_color=ERROR,
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(
                size=20,
                weight="bold",
            ),
            command=self.close,
        ).pack(
            side="right",
            padx=6,
            pady=7,
        )

        self.content = ctk.CTkFrame(
            self.card,
            fg_color=CARD,
            corner_radius=0,
        )
        self.content.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=(0, 10),
        )

        self.bind(
            "<Escape>",
            lambda _event: self.close(),
        )

        self.focus_set()

        self._animation_step = 0
        self.after(1, self.animate_open)

    def animate_open(self):
        if not self.winfo_exists():
            return

        positions = (0.485, 0.49, 0.495, 0.5)

        if self._animation_step >= len(positions):
            self.card.place_configure(rely=0.5)
            return

        self.card.place_configure(
            rely=positions[self._animation_step]
        )

        self._animation_step += 1
        self.after(18, self.animate_open)

    def close(self):
        if getattr(self, "_cancel_creation", False):
            return

        if getattr(self.root, "_active_modal", None) is self:
            self.root._active_modal = None

        self.destroy()


class DiscordDialog(ModalOverlay):
    def __init__(
        self,
        master,
        title,
        message,
        dialog_type="info",
        confirm_text="Понятно",
        cancel_text=None,
        on_confirm=None,
    ):
        super().__init__(
            master=master,
            width=460,
            height=320,
        )

        if getattr(self, "_cancel_creation", False):
            return

        self.on_confirm = on_confirm

        color, icon = self.get_dialog_style(
            dialog_type
        )

        icon_frame = ctk.CTkFrame(
            self.content,
            width=58,
            height=58,
            fg_color=self.get_icon_background(dialog_type),
            corner_radius=29,
            border_width=1,
            border_color=color,
        )
        icon_frame.pack(pady=(22, 10))
        icon_frame.pack_propagate(False)

        ctk.CTkLabel(
            icon_frame,
            text=icon,
            text_color=color,
            font=ctk.CTkFont(
                size=29,
                weight="bold",
            ),
        ).pack(expand=True)

        ctk.CTkLabel(
            self.content,
            text=title,
            text_color=TEXT,
            font=ctk.CTkFont(
                size=20,
                weight="bold",
            ),
        ).pack(pady=(0, 7))

        ctk.CTkLabel(
            self.content,
            text=message,
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=14),
            justify="center",
            wraplength=370,
        ).pack(
            padx=25,
            pady=(0, 18),
        )

        buttons = ctk.CTkFrame(
            self.content,
            fg_color="transparent",
        )
        buttons.pack(
            fill="x",
            padx=28,
            pady=(0, 22),
        )

        if cancel_text:
            ctk.CTkButton(
                buttons,
                text=cancel_text,
                height=44,
                corner_radius=8,
                fg_color="#31343C",
                hover_color="#3B404A",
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

        confirm_button = ctk.CTkButton(
            buttons,
            text=confirm_text,
            height=44,
            corner_radius=8,
            fg_color=color,
            hover_color=self.get_hover_color(dialog_type),
            text_color="#FFFFFF",
            font=ctk.CTkFont(
                size=14,
                weight="bold",
            ),
            command=self.confirm,
        )
        confirm_button.pack(
            side="left",
            fill="x",
            expand=True,
            padx=(7 if cancel_text else 0, 0),
        )

        self.bind(
            "<Return>",
            lambda _event: self.confirm(),
        )

        confirm_button.focus_set()

    def confirm(self):
        callback = self.on_confirm
        self.close()

        if callback:
            callback()

    @staticmethod
    def get_dialog_style(dialog_type):
        styles = {
            "info": (PRIMARY, "i"),
            "success": (SUCCESS, "✓"),
            "warning": (WARNING, "!"),
            "error": (ERROR, "×"),
            "question": (PRIMARY, "?"),
        }

        return styles.get(
            dialog_type,
            styles["info"],
        )

    @staticmethod
    def get_icon_background(dialog_type):
        backgrounds = {
            "info": "#253B5C",
            "success": "#203E30",
            "warning": "#4A3822",
            "error": "#49282B",
            "question": "#253B5C",
        }

        return backgrounds.get(
            dialog_type,
            "#253B5C",
        )

    @staticmethod
    def get_hover_color(dialog_type):
        colors = {
            "info": "#246BCE",
            "success": "#219653",
            "warning": "#D9822B",
            "error": "#C74343",
            "question": "#246BCE",
        }

        return colors.get(
            dialog_type,
            "#246BCE",
        )


class ToastNotification(ctk.CTkFrame):
    WIDTH = 340
    HEIGHT = 84

    def __init__(
        self,
        master,
        title,
        message,
        toast_type="success",
        duration=2500,
    ):
        self.root = master.winfo_toplevel()

        current_toast = getattr(self.root, "_active_toast", None)

        if current_toast and current_toast.winfo_exists():
            current_toast.destroy()

        self.root._active_toast = self

        super().__init__(
            self.root,
            width=self.WIDTH,
            height=self.HEIGHT,
            fg_color=BACKGROUND,
            corner_radius=12,
            border_width=1,
            border_color="#424754",
        )

        self.pack_propagate(False)

        color, icon = self.get_toast_style(toast_type)

        accent = ctk.CTkFrame(
            self,
            width=5,
            fg_color=color,
            corner_radius=3,
        )
        accent.pack(
            side="left",
            fill="y",
        )

        icon_frame = ctk.CTkFrame(
            self,
            width=42,
            height=42,
            fg_color=self.get_icon_background(toast_type),
            corner_radius=21,
        )
        icon_frame.pack(
            side="left",
            padx=(14, 10),
        )
        icon_frame.pack_propagate(False)

        ctk.CTkLabel(
            icon_frame,
            text=icon,
            text_color=color,
            font=ctk.CTkFont(
                size=21,
                weight="bold",
            ),
        ).pack(expand=True)

        text_frame = ctk.CTkFrame(
            self,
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
            text_color=TEXT,
            font=ctk.CTkFont(
                size=14,
                weight="bold",
            ),
            anchor="w",
        ).pack(
            fill="x",
        )

        ctk.CTkLabel(
            text_frame,
            text=message,
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=12),
            anchor="w",
            wraplength=220,
        ).pack(
            fill="x",
            pady=(3, 0),
        )

        ctk.CTkButton(
            self,
            text="×",
            width=28,
            height=28,
            corner_radius=6,
            fg_color="transparent",
            hover_color="#363A45",
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(
                size=17,
                weight="bold",
            ),
            command=self.close,
        ).pack(
            side="right",
            padx=(5, 10),
        )

        self._target_x = 18
        self._current_x = -self.WIDTH
        self._bottom_offset = 18

        self.place(
            x=self._current_x,
            rely=1.0,
            y=-(self.HEIGHT + self._bottom_offset),
        )
        self.lift()

        self.after(1, self.animate_in)
        self.after(duration, self.animate_out)

    def animate_in(self):
        if not self.winfo_exists():
            return

        distance = self._target_x - self._current_x

        if abs(distance) <= 2:
            self._current_x = self._target_x
            self.place_configure(x=self._current_x)
            return

        self._current_x += max(2, int(distance * 0.24))
        self.place_configure(x=self._current_x)
        self.after(16, self.animate_in)

    def animate_out(self):
        if not self.winfo_exists():
            return

        self._current_x -= 28
        self.place_configure(x=self._current_x)

        if self._current_x <= -self.WIDTH:
            self.close()
            return

        self.after(16, self.animate_out)

    def close(self):
        if getattr(self.root, "_active_toast", None) is self:
            self.root._active_toast = None

        self.destroy()

    @staticmethod
    def get_toast_style(toast_type):
        styles = {
            "success": (SUCCESS, "✓"),
            "error": (ERROR, "×"),
            "warning": (WARNING, "!"),
            "info": (PRIMARY, "i"),
        }

        return styles.get(
            toast_type,
            styles["success"],
        )

    @staticmethod
    def get_icon_background(toast_type):
        backgrounds = {
            "success": "#203E30",
            "error": "#49282B",
            "warning": "#4A3822",
            "info": "#253B5C",
        }

        return backgrounds.get(
            toast_type,
            "#203E30",
        )


def show_toast(
    master,
    title,
    message,
    toast_type="success",
    duration=2500,
):
    return ToastNotification(
        master=master,
        title=title,
        message=message,
        toast_type=toast_type,
        duration=duration,
    )


def show_info(master, title, message):
    return DiscordDialog(
        master=master,
        title=title,
        message=message,
        dialog_type="info",
    )


def show_success(master, title, message):
    return DiscordDialog(
        master=master,
        title=title,
        message=message,
        dialog_type="success",
    )


def show_warning(master, title, message):
    return DiscordDialog(
        master=master,
        title=title,
        message=message,
        dialog_type="warning",
    )


def show_error(master, title, message):
    return DiscordDialog(
        master=master,
        title=title,
        message=message,
        dialog_type="error",
    )


def ask_confirmation(
    master,
    title,
    message,
    on_confirm,
):
    return DiscordDialog(
        master=master,
        title=title,
        message=message,
        dialog_type="question",
        confirm_text="Подтвердить",
        cancel_text="Отмена",
        on_confirm=on_confirm,
    )