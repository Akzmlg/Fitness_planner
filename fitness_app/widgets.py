import calendar
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date, timedelta

from fitness_app.utils import shift_date


def bind_click(widget, cb):
    """Привязать одинарный клик ко всему поддереву."""
    widget.bind("<Button-1>", cb)
    for ch in widget.winfo_children():
        bind_click(ch, cb)


def bind_double_click(widget, cb):
    """Привязать двойной клик ко всему поддереву."""
    widget.bind("<Double-1>", cb)
    for ch in widget.winfo_children():
        bind_double_click(ch, cb)


def build_nav(parent, screen):
    """Стандартная панель навигации по датам."""
    nav = ttk.Frame(parent)
    ttk.Button(nav, text="◀", width=3,
               command=lambda: screen.shift(-1)).pack(side="left")
    screen.date_entry = ttk.Entry(nav, width=12)
    screen.date_entry.pack(side="left", padx=3)
    screen.date_entry.bind("<Return>", lambda e: screen.go_to_entry())
    ttk.Button(nav, text="Перейти", command=screen.go_to_entry).pack(side="left")
    ttk.Button(nav, text="▶", width=3,
               command=lambda: screen.shift(1)).pack(side="left", padx=3)
    ttk.Button(nav, text="Сегодня", command=screen.today).pack(side="left", padx=3)
    ttk.Label(nav, text="Вид:").pack(side="left", padx=(15, 3))
    for val, txt in [("day", "День"), ("week", "Неделя"), ("month", "Месяц")]:
        ttk.Radiobutton(nav, text=txt, value=val,
                        variable=screen.view_mode,
                        command=screen.refresh).pack(side="left")
    return nav


def render_calendar(parent, current_date, view_mode, day_renderer):
    """Строит сетку календаря (день/неделя/месяц), вызывает day_renderer(cell, d, expanded)."""
    for w in parent.winfo_children():
        w.destroy()
    for i in range(12):
        parent.grid_rowconfigure(i, weight=0)
        parent.grid_columnconfigure(i, weight=0)

    if view_mode == "day":
        weeks = [[current_date]]
        show_header = False
        cols = 1
    elif view_mode == "week":
        start = current_date - timedelta(days=current_date.weekday())
        weeks = [[start + timedelta(days=i) for i in range(7)]]
        show_header = True
        cols = 7
    else:
        cal = calendar.Calendar(firstweekday=0)
        weeks = cal.monthdatescalendar(current_date.year, current_date.month)
        show_header = True
        cols = 7

    for c in range(cols):
        parent.grid_columnconfigure(c, weight=1, uniform="col")

    ro = 0
    if show_header:
        for i, dn in enumerate(["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]):
            tk.Label(parent, text=dn, font=("Arial", 9, "bold"),
                     bg="#e8e8e8").grid(row=0, column=i, sticky="nsew", padx=1, pady=1)
        ro = 1

    for r, week in enumerate(weeks):
        parent.grid_rowconfigure(r + ro, weight=1)
        for c, d in enumerate(week):
            cell = tk.Frame(parent, borderwidth=1, relief="solid", bg="white")
            cell.grid(row=r + ro, column=c, sticky="nsew", padx=1, pady=1)
            day_renderer(cell, d, view_mode == "day")


class NavMixin:
    """Логика навигации по датам — общая для экранов."""

    def shift(self, direction):
        self.current_date = shift_date(self.current_date, self.view_mode.get(), direction)
        self.refresh()

    def go_to_entry(self):
        try:
            d = date.fromisoformat(self.date_entry.get().strip())
        except ValueError:
            messagebox.showerror("Ошибка", "Неверный формат даты. Пример: 2024-05-17")
            return
        self.current_date = d
        self.refresh()

    def today(self):
        self.current_date = date.today()
        self.refresh()