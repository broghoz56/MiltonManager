import tkinter as tk
from datetime import datetime

import customtkinter as ctk

from src.ui.theme import (
    BACKGROUND,
    BORDER,
    CARD,
    CARD_CORNER_RADIUS,
    PRIMARY,
    SUCCESS,
    TEXT,
    TEXT_MUTED,
    WARNING,
)


class Analytics(ctk.CTkFrame):
    PERIODS = ("Сегодня", "7 дней", "30 дней", "Всё время")

    def __init__(self, master, database):
        super().__init__(master, fg_color=BACKGROUND, corner_radius=0)
        self.database = database
        self.selected_period = ctk.StringVar(value="Всё время")
        self.chart_data = []

        self.scroll = ctk.CTkScrollableFrame(
            self,
            fg_color=BACKGROUND,
            corner_radius=0,
            scrollbar_button_color=CARD,
            scrollbar_button_hover_color=PRIMARY,
        )
        self.scroll.pack(fill="both", expand=True)

        self.create_header()
        self.create_summary_cards()
        self.create_statistics_section()
        self.create_chart_section()
        self.create_category_section()
        self.refresh_analytics()

    def create_header(self):
        header = ctk.CTkFrame(self.scroll, fg_color="transparent")
        header.pack(fill="x", padx=30, pady=(25, 15))

        title_box = ctk.CTkFrame(header, fg_color="transparent")
        title_box.pack(side="left")

        ctk.CTkLabel(
            title_box,
            text="Аналитика",
            text_color=TEXT,
            font=ctk.CTkFont(size=28, weight="bold"),
        ).pack(anchor="w")

        self.period_caption = ctk.CTkLabel(
            title_box,
            text="Финансовая статистика за всё время",
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=13),
        )
        self.period_caption.pack(anchor="w", pady=(3, 0))

        actions = ctk.CTkFrame(header, fg_color="transparent")
        actions.pack(side="right")

        self.period_menu = ctk.CTkOptionMenu(
            actions,
            values=list(self.PERIODS),
            variable=self.selected_period,
            command=self.change_period,
            width=135,
            height=36,
            fg_color=CARD,
            button_color=PRIMARY,
            button_hover_color=PRIMARY,
            dropdown_fg_color=CARD,
            dropdown_hover_color=PRIMARY,
            text_color=TEXT,
        )
        self.period_menu.pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            actions,
            text="Обновить",
            width=115,
            height=36,
            fg_color=PRIMARY,
            command=self.refresh_analytics,
        ).pack(side="left")

    def create_summary_cards(self):
        frame = ctk.CTkFrame(self.scroll, fg_color="transparent")
        frame.pack(fill="x", padx=30, pady=(0, 15))
        for column in range(3):
            frame.grid_columnconfigure(column, weight=1)

        self.income_value = self.create_card(
            frame, "Общий доход", "Все поступления", 0, SUCCESS, (0, 8)
        )
        self.expense_value = self.create_card(
            frame, "Общие расходы", "Все списания", 1, WARNING, 8
        )
        self.profit_value = self.create_card(
            frame, "Чистая прибыль", "Доход минус расход", 2, PRIMARY, (8, 0)
        )

    def create_card(self, master, title, subtitle, column, value_color, padx):
        card = ctk.CTkFrame(
            master,
            fg_color=CARD,
            corner_radius=CARD_CORNER_RADIUS,
            border_width=1,
            border_color=BORDER,
        )
        card.grid(row=0, column=column, sticky="ew", padx=padx, pady=5)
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

        value = ctk.CTkLabel(
            card,
            text="0 $",
            text_color=value_color,
            font=ctk.CTkFont(
                size=19,
                weight="bold",
            ),
        )
        value.pack(
            anchor="w",
            padx=18,
            pady=(0, 2),
        )

        ctk.CTkLabel(
            card,
            text=subtitle,
            text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=11),
        ).pack(
            anchor="w",
            padx=18,
            pady=(0, 12),
        )
        return value

    def create_statistics_section(self):
        self.create_section_title("Общая статистика")
        frame = ctk.CTkFrame(
            self.scroll,
            fg_color=CARD,
            corner_radius=CARD_CORNER_RADIUS,
            border_width=1,
            border_color=BORDER,
        )
        frame.pack(fill="x", padx=30, pady=(0, 15))
        for column in range(3):
            frame.grid_columnconfigure(column, weight=1)

        self.operation_count_value = self.create_stat_item(frame, "Всего операций", 0, 0)
        self.income_count_value = self.create_stat_item(frame, "Доходных операций", 0, 1)
        self.expense_count_value = self.create_stat_item(frame, "Расходных операций", 0, 2)
        self.average_income_value = self.create_stat_item(frame, "Средний доход", 1, 0)
        self.average_expense_value = self.create_stat_item(frame, "Средний расход", 1, 1)
        self.best_category_value = self.create_stat_item(frame, "Лучшая категория", 1, 2)

    def create_stat_item(self, master, title, row, column):
        item = ctk.CTkFrame(master, fg_color="transparent", height=84)
        item.grid(row=row, column=column, sticky="ew", padx=12, pady=8)
        item.grid_propagate(False)

        ctk.CTkLabel(
            item, text=title, text_color=TEXT_MUTED,
            font=ctk.CTkFont(size=13)
        ).pack(anchor="w", padx=8, pady=(11, 3))

        value = ctk.CTkLabel(
            item, text="0", text_color=TEXT,
            font=ctk.CTkFont(size=18, weight="bold")
        )
        value.pack(anchor="w", padx=8)
        return value

    def create_chart_section(self):
        self.create_section_title("Динамика по дням")
        chart_card = ctk.CTkFrame(
            self.scroll,
            fg_color=CARD,
            corner_radius=CARD_CORNER_RADIUS,
            border_width=1,
            border_color=BORDER,
        )
        chart_card.pack(fill="x", padx=30, pady=(0, 15))

        legend = ctk.CTkFrame(chart_card, fg_color="transparent")
        legend.pack(fill="x", padx=18, pady=(14, 0))
        self.create_legend_item(legend, "Доход", SUCCESS)
        self.create_legend_item(legend, "Расход", WARNING)
        self.create_legend_item(legend, "Прибыль", PRIMARY)

        self.chart_canvas = tk.Canvas(
            chart_card,
            height=245,
            background=CARD,
            highlightthickness=0,
            bd=0,
        )
        self.chart_canvas.pack(fill="x", padx=15, pady=(5, 15))
        self.chart_canvas.bind("<Configure>", lambda _event: self.draw_chart())

    def create_legend_item(self, master, text, color):
        box = ctk.CTkFrame(master, fg_color="transparent")
        box.pack(side="left", padx=(0, 18))
        ctk.CTkLabel(box, text="●", text_color=color, font=ctk.CTkFont(size=14)).pack(side="left")
        ctk.CTkLabel(box, text=text, text_color=TEXT_MUTED, font=ctk.CTkFont(size=12)).pack(side="left", padx=(4, 0))

    def create_category_section(self):
        self.create_section_title("Статистика по категориям")
        self.category_frame = ctk.CTkFrame(
            self.scroll,
            fg_color=CARD,
            corner_radius=CARD_CORNER_RADIUS,
            border_width=1,
            border_color=BORDER,
        )
        self.category_frame.pack(fill="x", padx=30, pady=(0, 25))

    def create_section_title(self, text):
        ctk.CTkLabel(
            self.scroll,
            text=text,
            text_color=TEXT,
            font=ctk.CTkFont(size=20, weight="bold"),
        ).pack(anchor="w", padx=30, pady=(5, 10))

    def change_period(self, _value=None):
        self.refresh_analytics()

    def refresh_analytics(self):
        period = self.selected_period.get()
        start_date, end_date = self.database.get_period_dates(period)
        summary = self.database.get_analytics_summary(start_date, end_date)
        categories = self.database.get_category_statistics_for_period(start_date, end_date)
        best_category = self.database.get_best_category_for_period(start_date, end_date)
        self.chart_data = self.database.get_daily_analytics(start_date, end_date)

        captions = {
            "Сегодня": "Финансовая статистика за сегодня",
            "7 дней": "Финансовая статистика за последние 7 дней",
            "30 дней": "Финансовая статистика за последние 30 дней",
            "Всё время": "Финансовая статистика за всё время",
        }
        self.period_caption.configure(text=captions.get(period, captions["Всё время"]))

        self.income_value.configure(text=self.format_money(summary["income"]))
        self.expense_value.configure(text=self.format_money(summary["expenses"]))
        self.profit_value.configure(
            text=self.format_money(summary["profit"]),
            text_color=SUCCESS if summary["profit"] >= 0 else WARNING,
        )
        self.operation_count_value.configure(text=str(summary["operation_count"]))
        self.income_count_value.configure(text=str(summary["income_count"]))
        self.expense_count_value.configure(text=str(summary["expense_count"]))
        self.average_income_value.configure(text=self.format_money(summary["average_income"]))
        self.average_expense_value.configure(text=self.format_money(summary["average_expense"]))
        self.best_category_value.configure(
            text=best_category["category"] if best_category else "Нет данных"
        )

        self.refresh_categories(categories)
        self.draw_chart()

    def refresh_categories(self, statistics):
        for widget in self.category_frame.winfo_children():
            widget.destroy()

        if not statistics:
            ctk.CTkLabel(
                self.category_frame,
                text="За выбранный период операций пока нет",
                text_color=TEXT_MUTED,
                font=ctk.CTkFont(size=15),
            ).pack(pady=35)
            return

        header = ctk.CTkFrame(self.category_frame, fg_color="transparent", height=38)
        header.pack(fill="x", padx=14, pady=(8, 2))
        header.pack_propagate(False)
        self.create_table_label(header, "Категория", 155, bold=True)
        self.create_table_label(header, "Доход", 135, bold=True)
        self.create_table_label(header, "Расход", 135, bold=True)
        self.create_table_label(header, "Прибыль", 135, bold=True)
        self.create_table_label(header, "Операций", expand=True, bold=True)

        max_income = max((row[1] for row in statistics), default=1) or 1
        for category, income, expenses, count in statistics:
            profit = income - expenses
            row = ctk.CTkFrame(self.category_frame, fg_color="transparent", height=56)
            row.pack(fill="x", padx=14, pady=2)
            row.pack_propagate(False)

            category_box = ctk.CTkFrame(row, fg_color="transparent", width=155)
            category_box.pack(side="left", fill="y", padx=5)
            category_box.pack_propagate(False)
            ctk.CTkLabel(
                category_box, text=category, text_color=TEXT, anchor="w",
                font=ctk.CTkFont(size=13, weight="bold")
            ).pack(fill="x", pady=(7, 2))
            ctk.CTkProgressBar(
                category_box,
                height=5,
                progress_color=PRIMARY,
                fg_color=BORDER,
            ).pack(fill="x")
            progress = category_box.winfo_children()[-1]
            progress.set(max(0, min(1, income / max_income)))

            self.create_table_label(row, self.format_money(income), 135, text_color=SUCCESS)
            self.create_table_label(row, self.format_money(expenses), 135, text_color=WARNING)
            self.create_table_label(
                row, self.format_money(profit), 135,
                text_color=SUCCESS if profit >= 0 else WARNING,
            )
            self.create_table_label(row, str(count), expand=True)

    def draw_chart(self):
        canvas = self.chart_canvas
        if not canvas.winfo_exists():
            return
        canvas.delete("all")
        width = max(canvas.winfo_width(), 300)
        height = max(canvas.winfo_height(), 200)
        left, right, top, bottom = 58, 18, 18, 38
        plot_width = width - left - right
        plot_height = height - top - bottom

        if not self.chart_data:
            canvas.create_text(
                width / 2, height / 2,
                text="Нет данных для построения графика",
                fill=TEXT_MUTED,
                font=("Segoe UI", 12),
            )
            return

        values = []
        for _, income, expenses in self.chart_data:
            values.extend((income, expenses, income - expenses))
        max_value = max(max(values), 0)
        min_value = min(min(values), 0)
        span = max(max_value - min_value, 1)

        def y_pos(value):
            return top + ((max_value - value) / span) * plot_height

        grid_color = BORDER
        for step in range(5):
            value = max_value - (span * step / 4)
            y = top + (plot_height * step / 4)
            canvas.create_line(left, y, width - right, y, fill=grid_color)
            canvas.create_text(
                left - 8, y,
                text=self.compact_money(value),
                fill=TEXT_MUTED,
                anchor="e",
                font=("Segoe UI", 8),
            )

        zero_y = y_pos(0)
        canvas.create_line(left, zero_y, width - right, zero_y, fill=TEXT_MUTED)

        count = len(self.chart_data)
        x_step = plot_width / max(count - 1, 1)
        series = ((1, SUCCESS), (2, WARNING), (None, PRIMARY))

        for index_key, color in series:
            points = []
            for index, (_, income, expenses) in enumerate(self.chart_data):
                value = income - expenses if index_key is None else (income if index_key == 1 else expenses)
                x = left + index * x_step
                points.extend((x, y_pos(value)))
            if len(points) >= 4:
                canvas.create_line(*points, fill=color, width=2, smooth=True)
            elif points:
                canvas.create_oval(points[0] - 3, points[1] - 3, points[0] + 3, points[1] + 3, fill=color, outline=color)

        label_indexes = self.get_label_indexes(count, 6)
        for index in label_indexes:
            date_text = self.format_chart_date(self.chart_data[index][0])
            x = left + index * x_step
            canvas.create_text(
                x, height - 18,
                text=date_text,
                fill=TEXT_MUTED,
                font=("Segoe UI", 8),
            )

    @staticmethod
    def get_label_indexes(count, maximum):
        if count <= maximum:
            return list(range(count))
        step = (count - 1) / (maximum - 1)
        return sorted({round(step * index) for index in range(maximum)})

    @staticmethod
    def format_chart_date(value):
        try:
            return datetime.strptime(value, "%Y-%m-%d").strftime("%d.%m")
        except (TypeError, ValueError):
            return str(value)

    @staticmethod
    def compact_money(value):
        number = float(value or 0)
        absolute = abs(number)
        if absolute >= 1_000_000:
            return f"{number / 1_000_000:.1f}м"
        if absolute >= 1_000:
            return f"{number / 1_000:.0f}к"
        return f"{number:.0f}"

    def create_table_label(
        self, master, text, width=None, expand=False,
        bold=False, text_color=TEXT,
    ):
        label = ctk.CTkLabel(
            master,
            text=text,
            text_color=text_color,
            anchor="w",
            font=ctk.CTkFont(size=13, weight="bold" if bold else "normal"),
        )
        if expand:
            label.pack(side="left", fill="x", expand=True, padx=5)
        else:
            label.pack(side="left", padx=5)
            label.configure(width=width)

    @staticmethod
    def format_money(value):
        try:
            number = float(value)
        except (TypeError, ValueError):
            number = 0
        return f"{number:,.0f} $".replace(",", " ")