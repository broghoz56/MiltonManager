import customtkinter as ctk

from src.ui.add_fish_catch import AddFishCatchWindow
from src.ui.components.fish_card import FishCard
from src.ui.dialogs import (
    show_success,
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


class FishingPage(ctk.CTkFrame):
    """Страница учёта улова и дохода от рыбалки."""

    def __init__(self, master, database):
        super().__init__(
            master,
            fg_color=BACKGROUND,
            corner_radius=0,
        )

        self.database = database

        self.create_header()
        self.create_summary_cards()
        self.create_catches_section()
        self.create_statistics_section()

        self.refresh_page()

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
            text="🎣 Рыбалка PRO",
            text_color=TEXT,
            font=ctk.CTkFont(
                size=28,
                weight="bold",
            ),
        ).pack(anchor="w")

        ctk.CTkLabel(
            title_frame,
            text="Учёт улова, цен и дохода от рыбалки",
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=14),
        ).pack(
            anchor="w",
            pady=(3, 0),
        )

        ctk.CTkButton(
            header,
            text="+ Добавить улов",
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
            command=self.open_add_catch,
        ).pack(side="right")

    def create_summary_cards(self):
        cards_frame = ctk.CTkFrame(
            self,
            fg_color="transparent",
        )
        cards_frame.pack(
            fill="x",
            padx=30,
            pady=(0, 14),
        )

        for column in range(3):
            cards_frame.grid_columnconfigure(column, weight=1)

        self.today_income_value = self.create_summary_card(
            cards_frame,
            column=0,
            title="Доход сегодня",
            icon="$",
            value_color=SUCCESS,
            padx=(0, 7),
        )

        self.today_quantity_value = self.create_summary_card(
            cards_frame,
            column=1,
            title="Рыбы сегодня",
            icon="🐟",
            value_color=PRIMARY,
            padx=7,
        )

        self.total_catches_value = self.create_summary_card(
            cards_frame,
            column=2,
            title="Всего записей",
            icon="≡",
            value_color=WARNING,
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
        )
        card.grid(
            row=0,
            column=column,
            sticky="ew",
            padx=padx,
        )
        top_row = ctk.CTkFrame(
            card,
            fg_color="transparent",
        )
        top_row.pack(
            fill="x",
            padx=16,
            pady=(10, 2),
        )

        ctk.CTkLabel(
            top_row,
            text=title,
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=13),
        ).pack(side="left")

        icon_frame = ctk.CTkFrame(
            top_row,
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
                size=19,
                weight="bold",
            ),
        )
        value_label.pack(
            anchor="w",
            padx=16,
            pady=(0, 12),
        )

        return value_label

    def create_catches_section(self):
        section_header = ctk.CTkFrame(
            self,
            fg_color="transparent",
        )
        section_header.pack(
            fill="x",
            padx=30,
            pady=(4, 9),
        )

        title_frame = ctk.CTkFrame(
            section_header,
            fg_color="transparent",
        )
        title_frame.pack(side="left")

        ctk.CTkLabel(
            title_frame,
            text="Последние уловы",
            text_color=TEXT,
            font=ctk.CTkFont(
                size=21,
                weight="bold",
            ),
        ).pack(anchor="w")

        ctk.CTkLabel(
            title_frame,
            text="Последние 20 записей",
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=12),
        ).pack(
            anchor="w",
            pady=(2, 0),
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

        catches_container = ctk.CTkFrame(
            self,
            fg_color=CARD,
            corner_radius=CARD_CORNER_RADIUS,
            border_width=1,
            border_color=BORDER,
            height=255,
        )
        catches_container.pack(
            fill="x",
            padx=30,
            pady=(0, 14),
        )
        catches_container.pack_propagate(False)

        self.catches_frame = ctk.CTkScrollableFrame(
            catches_container,
            fg_color="transparent",
            corner_radius=0,
            scrollbar_button_color="#4B5563",
            scrollbar_button_hover_color="#64748B",
        )
        self.catches_frame.pack(
            fill="both",
            expand=True,
            padx=(10, 6),
            pady=10,
        )

    def create_statistics_section(self):
        section_header = ctk.CTkFrame(
            self,
            fg_color="transparent",
        )
        section_header.pack(
            fill="x",
            padx=30,
            pady=(3, 9),
        )

        ctk.CTkLabel(
            section_header,
            text="Статистика по видам рыбы",
            text_color=TEXT,
            font=ctk.CTkFont(
                size=21,
                weight="bold",
            ),
        ).pack(side="left")

        ctk.CTkLabel(
            section_header,
            text="Количество, средняя цена и общий доход",
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=12),
        ).pack(
            side="left",
            padx=(12, 0),
            pady=(4, 0),
        )

        self.statistics_frame = ctk.CTkScrollableFrame(
            self,
            fg_color="transparent",
            corner_radius=0,
            height=150,
            scrollbar_button_color="#4B5563",
            scrollbar_button_hover_color="#64748B",
        )
        self.statistics_frame.pack(
            fill="both",
            expand=True,
            padx=24,
            pady=(0, 20),
        )

    def refresh_page(self):
        try:
            catches = self.database.get_recent_fish_catches(limit=20)
            today_income = self.database.get_today_fishing_income()
            today_quantity = self.database.get_today_fish_quantity()
            all_catches = self.database.get_all_fish_catches()
        except Exception as error:
            self.show_catches_error(
                f"Не удалось загрузить данные рыбалки:\n{error}"
            )
            return

        self.today_income_value.configure(
            text=self.format_money(today_income)
        )
        self.today_quantity_value.configure(
            text=f"{int(self.to_number(today_quantity))} шт."
        )
        self.total_catches_value.configure(
            text=str(len(all_catches))
        )

        self.refresh_catches(catches)
        self.refresh_statistics()

    def refresh_catches(self, catches):
        for widget in self.catches_frame.winfo_children():
            widget.destroy()

        if not catches:
            self.show_empty_catches()
            return

        for index, catch in enumerate(catches):
            card = FishCard(
                master=self.catches_frame,
                catch=catch,
                on_delete=self.delete_catch,
            )
            card.pack(
                fill="x",
                padx=2,
                pady=(2 if index == 0 else 4, 4),
            )

    def refresh_statistics(self):
        for widget in self.statistics_frame.winfo_children():
            widget.destroy()

        try:
            statistics = self.database.get_fishing_statistics()
        except Exception as error:
            self.show_statistics_error(
                f"Не удалось загрузить статистику:\n{error}"
            )
            return

        if not statistics:
            empty = ctk.CTkFrame(
                self.statistics_frame,
                fg_color=CARD,
                corner_radius=CARD_CORNER_RADIUS,
                border_width=1,
                border_color=BORDER,
                height=88,
            )
            empty.pack(
                fill="x",
                padx=6,
                pady=4,
            )
            empty.pack_propagate(False)

            ctk.CTkLabel(
                empty,
                text="Статистика появится после добавления улова",
                text_color=TEXT_MUTED,
                font=ctk.CTkFont(size=15),
            ).pack(expand=True)
            return

        columns = 3
        for column in range(columns):
            self.statistics_frame.grid_columnconfigure(
                column,
                weight=1,
            )

        for index, item in enumerate(statistics):
            try:
                fish_name, quantity, income, average_price = item
            except (TypeError, ValueError):
                continue

            row = index // columns
            column = index % columns

            self.create_stat_card(
                self.statistics_frame,
                row=row,
                column=column,
                fish_name=fish_name,
                quantity=quantity,
                income=income,
                average_price=average_price,
            )

    def create_stat_card(
        self,
        master,
        row,
        column,
        fish_name,
        quantity,
        income,
        average_price,
    ):
        card = ctk.CTkFrame(
            master,
            fg_color=CARD,
            corner_radius=CARD_CORNER_RADIUS,
            border_width=1,
            border_color=BORDER,
            height=142,
        )
        card.grid(
            row=row,
            column=column,
            sticky="ew",
            padx=6,
            pady=6,
        )
        card.grid_propagate(False)

        top = ctk.CTkFrame(
            card,
            fg_color="transparent",
        )
        top.pack(
            fill="x",
            padx=14,
            pady=(12, 4),
        )

        ctk.CTkLabel(
            top,
            text=f"🐟 {fish_name}",
            text_color=TEXT,
            font=ctk.CTkFont(
                size=15,
                weight="bold",
            ),
        ).pack(side="left")

        ctk.CTkLabel(
            top,
            text=f"{int(self.to_number(quantity))} шт.",
            text_color=PRIMARY,
            font=ctk.CTkFont(
                size=13,
                weight="bold",
            ),
        ).pack(side="right")

        ctk.CTkLabel(
            card,
            text=f"Средняя цена: {self.format_money(average_price)}",
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=12),
        ).pack(
            anchor="w",
            padx=14,
            pady=(2, 2),
        )

        ctk.CTkLabel(
            card,
            text=self.format_money(income),
            text_color=SUCCESS,
            font=ctk.CTkFont(
                size=17,
                weight="bold",
            ),
        ).pack(
            anchor="w",
            padx=14,
            pady=(0, 0),
        )

    def show_empty_catches(self):
        empty_state = ctk.CTkFrame(
            self.catches_frame,
            fg_color="transparent",
        )
        empty_state.pack(
            fill="both",
            expand=True,
            pady=28,
        )

        ctk.CTkLabel(
            empty_state,
            text="🎣",
            font=ctk.CTkFont(size=34),
        ).pack()

        ctk.CTkLabel(
            empty_state,
            text="Уловов пока нет",
            text_color=TEXT,
            font=ctk.CTkFont(
                size=18,
                weight="bold",
            ),
        ).pack(pady=(7, 3))

        ctk.CTkLabel(
            empty_state,
            text="Нажми «Добавить улов», чтобы создать первую запись.",
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=14),
        ).pack()

    def show_catches_error(self, message):
        for widget in self.catches_frame.winfo_children():
            widget.destroy()

        ctk.CTkLabel(
            self.catches_frame,
            text=message,
            text_color=ERROR,
            font=ctk.CTkFont(size=15),
            justify="center",
        ).pack(
            expand=True,
            pady=50,
        )

    def show_statistics_error(self, message):
        ctk.CTkLabel(
            self.statistics_frame,
            text=message,
            text_color=ERROR,
            font=ctk.CTkFont(size=15),
            justify="center",
        ).pack(pady=25)

    def delete_catch(self, catch_id):
        def confirm_delete():
            try:
                self.database.delete_fish_catch(catch_id)
            except Exception as error:
                show_error(
                    master=self,
                    title="Ошибка удаления",
                    message=str(error),
                )
                return

            self.refresh_page()

            show_success(
                master=self,
                title="Улов удалён",
                message="Запись об улове успешно удалена.",
            )

        ask_confirmation(
            master=self,
            title="Удаление улова",
            message=(
                "Удалить выбранную запись об улове?\n\n"
                "Связанная операция в истории тоже будет удалена, "
                "если она создавалась автоматически."
            ),
            on_confirm=confirm_delete,
        )

    def open_add_catch(self):
        AddFishCatchWindow(
            master=self,
            database=self.database,
            on_save=self.refresh_page,
        )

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