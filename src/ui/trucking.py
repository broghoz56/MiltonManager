import customtkinter as ctk

from src.ui.components.route_card import RouteCard
from src.ui.dialogs import (
    ModalOverlay,
    show_toast,
    show_error,
    ask_confirmation,
)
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


class TruckingPage(ctk.CTkFrame):
    """Страница учёта рейсов дальнобойщика."""

    def __init__(self, master, database):
        super().__init__(
            master,
            fg_color=BACKGROUND,
            corner_radius=0,
        )

        self.database = database

        self.create_header()
        self.create_summary_cards()
        self.create_routes_section()

        self.refresh_page()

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

        title_frame = ctk.CTkFrame(
            header,
            fg_color="transparent",
        )
        title_frame.pack(side="left")

        ctk.CTkLabel(
            title_frame,
            text="🚛 Дальнобой PRO",
            text_color=TEXT,
            font=ctk.CTkFont(
                size=28,
                weight="bold",
            ),
        ).pack(anchor="w")

        ctk.CTkLabel(
            title_frame,
            text="Учёт рейсов, топлива и чистой прибыли",
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=14),
        ).pack(
            anchor="w",
            pady=(3, 0),
        )

        ctk.CTkButton(
            header,
            text="+ Новый рейс",
            width=155,
            height=42,
            corner_radius=BUTTON_CORNER_RADIUS,
            fg_color=PRIMARY,
            hover_color=PRIMARY_HOVER,
            text_color=TEXT,
            font=ctk.CTkFont(
                size=14,
                weight="bold",
            ),
            command=self.open_add_route,
        ).pack(side="right")

    def create_summary_cards(self):
        cards_frame = ctk.CTkFrame(
            self,
            fg_color="transparent",
        )
        cards_frame.pack(
            fill="x",
            padx=30,
            pady=(0, 15),
        )

        for column in range(4):
            cards_frame.grid_columnconfigure(column, weight=1)

        self.income_value = self.create_summary_card(
            cards_frame,
            column=0,
            title="Общий доход",
            icon="↗",
            value_color=SUCCESS,
            padx=(0, 6),
        )

        self.fuel_value = self.create_summary_card(
            cards_frame,
            column=1,
            title="Топливо",
            icon="⛽",
            value_color=WARNING,
            padx=6,
        )

        self.profit_value = self.create_summary_card(
            cards_frame,
            column=2,
            title="Чистая прибыль",
            icon="$",
            value_color=SUCCESS,
            padx=6,
        )

        self.distance_value = self.create_summary_card(
            cards_frame,
            column=3,
            title="Общий пробег",
            icon="⌁",
            value_color=TEXT,
            padx=(6, 0),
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
        )
        card.grid(
            row=0,
            column=column,
            sticky="ew",
            padx=padx,
        )
        top = ctk.CTkFrame(
            card,
            fg_color="transparent",
        )
        top.pack(
            fill="x",
            padx=16,
            pady=(10, 2),
        )

        ctk.CTkLabel(
            top,
            text=title,
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=13),
        ).pack(side="left")

        icon_frame = ctk.CTkFrame(
            top,
            width=30,
            height=30,
            corner_radius=8,
            fg_color=BACKGROUND,
        )
        icon_frame.pack(side="right")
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

        value_label = ctk.CTkLabel(
            card,
            text="0",
            text_color=value_color,
            font=ctk.CTkFont(
                size=18,
                weight="bold",
            ),
        )
        value_label.pack(
            anchor="w",
            padx=16,
            pady=(0, 12),
        )

        return value_label

    def create_routes_section(self):
        section_header = ctk.CTkFrame(
            self,
            fg_color="transparent",
        )
        section_header.pack(
            fill="x",
            padx=30,
            pady=(4, 10),
        )

        title_frame = ctk.CTkFrame(
            section_header,
            fg_color="transparent",
        )
        title_frame.pack(side="left")

        ctk.CTkLabel(
            title_frame,
            text="Последние рейсы",
            text_color=TEXT,
            font=ctk.CTkFont(
                size=21,
                weight="bold",
            ),
        ).pack(anchor="w")

        ctk.CTkLabel(
            title_frame,
            text="Все сохранённые поездки",
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=12),
        ).pack(
            anchor="w",
            pady=(0, 0),
        )

        ctk.CTkButton(
            section_header,
            text="Обновить",
            width=110,
            height=36,
            corner_radius=BUTTON_CORNER_RADIUS,
            fg_color=CARD,
            hover_color=CARD_HOVER,
            border_width=1,
            border_color=BORDER,
            text_color=TEXT,
            command=self.refresh_page,
        ).pack(side="right")

        routes_container = ctk.CTkFrame(
            self,
            fg_color=CARD,
            corner_radius=CARD_CORNER_RADIUS,
            border_width=1,
            border_color=BORDER,
        )
        routes_container.pack(
            fill="both",
            expand=True,
            padx=30,
            pady=(0, 25),
        )

        self.routes_frame = ctk.CTkScrollableFrame(
            routes_container,
            fg_color="transparent",
            corner_radius=0,
            scrollbar_button_color="#4B5563",
            scrollbar_button_hover_color="#64748B",
        )
        self.routes_frame.pack(
            fill="both",
            expand=True,
            padx=(10, 6),
            pady=10,
        )

    def refresh_page(self):
        try:
            statistics = self.database.get_trucking_statistics()
            routes = self.database.get_trucking_routes()
        except Exception as error:
            self.render_error(
                f"Не удалось загрузить данные дальнобоя:\n{error}"
            )
            return

        self.income_value.configure(
            text=self.format_money(
                statistics.get("total_income", 0)
            )
        )

        self.fuel_value.configure(
            text=self.format_money(
                statistics.get("total_fuel_cost", 0)
            )
        )

        total_profit = self.to_number(
            statistics.get("total_profit", 0)
        )

        self.profit_value.configure(
            text=self.format_money(total_profit),
            text_color=SUCCESS if total_profit >= 0 else ERROR,
        )

        total_distance = self.to_number(
            statistics.get("total_distance", 0)
        )
        self.distance_value.configure(
            text=f"{total_distance:,.0f} км".replace(",", " ")
        )

        self.render_routes(routes)

    def render_routes(self, routes):
        for widget in self.routes_frame.winfo_children():
            widget.destroy()

        if not routes:
            self.show_empty_state()
            return

        for index, route in enumerate(routes):
            card = RouteCard(
                master=self.routes_frame,
                route=route,
                on_delete=self.delete_route,
            )
            card.pack(
                fill="x",
                padx=2,
                pady=(2 if index == 0 else 5, 5),
            )

    def render_error(self, message):
        for widget in self.routes_frame.winfo_children():
            widget.destroy()

        ctk.CTkLabel(
            self.routes_frame,
            text=message,
            text_color=ERROR,
            font=ctk.CTkFont(size=15),
            justify="center",
        ).pack(
            expand=True,
            pady=60,
        )

    def show_empty_state(self):
        empty_card = ctk.CTkFrame(
            self.routes_frame,
            fg_color="transparent",
        )
        empty_card.pack(
            fill="both",
            expand=True,
            pady=55,
        )

        ctk.CTkLabel(
            empty_card,
            text="🚛",
            font=ctk.CTkFont(size=38),
        ).pack()

        ctk.CTkLabel(
            empty_card,
            text="Рейсов пока нет",
            text_color=TEXT,
            font=ctk.CTkFont(
                size=18,
                weight="bold",
            ),
        ).pack(pady=(8, 4))

        ctk.CTkLabel(
            empty_card,
            text="Нажми «Новый рейс», чтобы добавить первую запись.",
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=14),
        ).pack()

    def open_add_route(self):
        modal = ModalOverlay(
            master=self,
            width=500,
            height=660,
        )

        content = modal.content

        ctk.CTkLabel(
            content,
            text="🚛 Добавить новый рейс",
            text_color=TEXT,
            font=ctk.CTkFont(
                size=23,
                weight="bold",
            ),
        ).pack(
            anchor="w",
            padx=25,
            pady=(20, 5),
        )

        ctk.CTkLabel(
            content,
            text="Заполни данные завершённого рейса",
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=13),
        ).pack(
            anchor="w",
            padx=25,
            pady=(0, 15),
        )

        form_frame = ctk.CTkFrame(
            content,
            fg_color=CARD,
            corner_radius=CARD_CORNER_RADIUS,
            border_width=1,
            border_color=BORDER,
        )
        form_frame.pack(
            fill="both",
            expand=True,
            padx=20,
            pady=(0, 20),
        )

        route_entry = self.create_form_entry(
            form_frame,
            label_text="Название маршрута",
            placeholder="Например: Los Santos → Paleto Bay",
        )
        distance_entry = self.create_form_entry(
            form_frame,
            label_text="Расстояние, км",
            placeholder="Например: 25",
        )
        income_entry = self.create_form_entry(
            form_frame,
            label_text="Доход за рейс",
            placeholder="Например: 35000",
        )
        fuel_entry = self.create_form_entry(
            form_frame,
            label_text="Расходы на топливо",
            placeholder="Например: 5000",
        )

        profit_preview = ctk.CTkLabel(
            form_frame,
            text="Расчётная прибыль: 0 $",
            text_color=PRIMARY,
            font=ctk.CTkFont(
                size=16,
                weight="bold",
            ),
        )
        profit_preview.pack(
            anchor="w",
            padx=22,
            pady=(16, 10),
        )

        def update_profit_preview(*_):
            income = self.parse_number(
                income_entry.get(),
                default=0,
            )
            fuel = self.parse_number(
                fuel_entry.get(),
                default=0,
            )
            profit = income - fuel

            profit_preview.configure(
                text=(
                    "Расчётная прибыль: "
                    f"{self.format_money(profit)}"
                ),
                text_color=SUCCESS if profit >= 0 else ERROR,
            )

        income_entry.bind("<KeyRelease>", update_profit_preview)
        fuel_entry.bind("<KeyRelease>", update_profit_preview)

        buttons_frame = ctk.CTkFrame(
            form_frame,
            fg_color="transparent",
        )
        buttons_frame.pack(
            fill="x",
            padx=22,
            pady=(12, 22),
        )

        ctk.CTkButton(
            buttons_frame,
            text="Отмена",
            height=46,
            corner_radius=BUTTON_CORNER_RADIUS,
            fg_color=BACKGROUND,
            hover_color=CARD_HOVER,
            border_width=1,
            border_color=BORDER,
            text_color=TEXT,
            command=modal.close,
        ).pack(
            side="left",
            fill="x",
            expand=True,
            padx=(0, 7),
        )

        ctk.CTkButton(
            buttons_frame,
            text="Сохранить рейс",
            height=46,
            corner_radius=BUTTON_CORNER_RADIUS,
            fg_color=PRIMARY,
            hover_color=PRIMARY_HOVER,
            text_color=TEXT,
            command=lambda: self.save_route(
                modal,
                route_entry,
                distance_entry,
                income_entry,
                fuel_entry,
            ),
        ).pack(
            side="left",
            fill="x",
            expand=True,
            padx=(7, 0),
        )

        route_entry.focus_set()

    def create_form_entry(
        self,
        master,
        label_text,
        placeholder,
    ):
        ctk.CTkLabel(
            master,
            text=label_text,
            text_color=TEXT,
            font=ctk.CTkFont(
                size=13,
                weight="bold",
            ),
        ).pack(
            anchor="w",
            padx=22,
            pady=(13, 5),
        )

        entry = ctk.CTkEntry(
            master,
            height=40,
            corner_radius=BUTTON_CORNER_RADIUS,
            fg_color=BACKGROUND,
            border_color=BORDER,
            text_color=TEXT,
            placeholder_text=placeholder,
            placeholder_text_color=TEXT_MUTED,
        )
        entry.pack(
            fill="x",
            padx=22,
        )

        return entry

    def save_route(
        self,
        modal,
        route_entry,
        distance_entry,
        income_entry,
        fuel_entry,
    ):
        route_name = route_entry.get().strip()

        try:
            distance = self.parse_number(distance_entry.get())
            income = self.parse_number(income_entry.get())
            fuel_cost = self.parse_number(fuel_entry.get())

            if not route_name:
                raise ValueError("Укажите название маршрута.")

            if distance <= 0:
                raise ValueError(
                    "Расстояние должно быть больше нуля."
                )

            if income < 0:
                raise ValueError(
                    "Доход не может быть отрицательным."
                )

            if fuel_cost < 0:
                raise ValueError(
                    "Расходы на топливо не могут быть отрицательными."
                )

            self.database.add_trucking_route(
                route_name=route_name,
                distance=distance,
                income=income,
                fuel_cost=fuel_cost,
            )

        except ValueError as error:
            show_error(
                master=modal,
                title="Ошибка",
                message=str(error),
            )
            return

        except Exception as error:
            show_error(
                master=modal,
                title="Ошибка сохранения",
                message=(
                    "Не удалось сохранить рейс.\n\n"
                    f"{error}"
                ),
            )
            return

        modal.close()
        self.refresh_page()

        show_toast(
            master=self,
            title="Рейс сохранён",
            message="Прибыль добавлена в историю операций.",
            toast_type="success",
            duration=2600,
        )

    def delete_route(self, route_id):
        def confirm_delete():
            try:
                deleted = self.database.delete_trucking_route(
                    route_id
                )
            except Exception as error:
                show_error(
                    master=self,
                    title="Ошибка удаления",
                    message=str(error),
                )
                return

            if deleted:
                self.refresh_page()
                show_toast(
                    master=self,
                    title="Рейс удалён",
                    message="Связанная операция тоже удалена.",
                    toast_type="success",
                    duration=2400,
                )
            else:
                show_error(
                    master=self,
                    title="Ошибка",
                    message="Рейс не найден.",
                )

        ask_confirmation(
            master=self,
            title="Удаление рейса",
            message=(
                "Удалить выбранный рейс?\n\n"
                "Связанная запись из истории операций "
                "тоже будет удалена."
            ),
            on_confirm=confirm_delete,
        )

    @staticmethod
    def parse_number(value, default=None):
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
                "Заполните все числовые поля."
            )

        try:
            return float(cleaned_value)
        except ValueError as error:
            raise ValueError(
                "В числовых полях можно использовать только числа."
            ) from error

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