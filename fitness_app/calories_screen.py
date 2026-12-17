import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date

from fitness_app.widgets import NavMixin, build_nav, render_calendar, bind_double_click
from fitness_app.utils import fmt, day_colors


class CaloriesScreen(NavMixin, ttk.Frame):
    def __init__(self, parent, app, db):
        super().__init__(parent, padding=8)
        self.app = app
        self.db = db
        self.view_mode = tk.StringVar(value="month")
        self.current_date = date.today()
        self._build()
        self.refresh()

    def _build(self):
        build_nav(self, self).pack(fill="x", pady=(0, 6))
        self.total_var = tk.StringVar()
        tk.Label(self, textvariable=self.total_var, font=("Arial", 12, "bold"),
                 fg="#1a4d8f").pack(anchor="w", pady=(0, 6))
        self.cal_frame = tk.Frame(self, bg="#dddddd")
        self.cal_frame.pack(fill="both", expand=True)

    def refresh(self):
        self.date_entry.delete(0, "end")
        self.date_entry.insert(0, self.current_date.isoformat())
        pid = self.db.current_profile_id
        total = self.db.query(
            "SELECT COALESCE(SUM(calories),0) FROM food "
            "WHERE profile_id=? AND date=?",
            (pid, self.current_date.isoformat()))[0][0]
        self.total_var.set(
            f"Количество калорий за {self.current_date.isoformat()}: "
            f"{fmt(total)} ккал")
        render_calendar(self.cal_frame, self.current_date,
                        self.view_mode.get(), self._render_day)

    def _render_day(self, cell, d, expanded):
        bg, fg = day_colors(d, self.current_date, self.view_mode.get())
        cell.configure(bg=bg)

        top = tk.Frame(cell, bg=bg)
        top.pack(fill="x")
        tk.Label(top, text=str(d.day), bg=bg, fg=fg,
                 font=("Arial", 10, "bold"), anchor="w").pack(side="left", padx=2)

        pid = self.db.current_profile_id
        foods = self.db.query(
            "SELECT name, calories FROM food "
            "WHERE profile_id=? AND date=? ORDER BY id",
            (pid, d.isoformat()))
        total = sum(c for _, c in foods)

        sum_lbl = tk.Label(cell, text=f"Σ {fmt(total)} ккал", bg=bg, fg="#a33333",
                           font=("Arial", 8, "bold"), anchor="w")
        sum_lbl.pack(side="bottom", fill="x", padx=2)

        max_lines = 40 if expanded else 3
        for i, (n, c) in enumerate(foods):
            if i >= max_lines:
                tk.Label(cell, text="...", bg=bg, fg=fg,
                         font=("Arial", 8), anchor="w").pack(fill="x", padx=2)
                break
            tk.Label(cell, text=f"{n}: {fmt(c)}", bg=bg, fg=fg,
                     font=("Arial", 8), anchor="w").pack(fill="x", padx=2)
        if not foods:
            tk.Label(cell, text="—", bg=bg, fg="#999999",
                     font=("Arial", 8), anchor="w").pack(fill="x", padx=2)

        bind_double_click(cell, lambda e, dd=d: self.open_food(dd))

    def open_food(self, d):
        FoodDialog(self, self.db, d, on_save=self.refresh)


class FoodDialog(tk.Toplevel):
    """Еда и калории за день."""

    def __init__(self, master, db, d, on_save=None):
        super().__init__(master)
        self.title(f"Учёт калорий — {d.isoformat()}")
        self.d = d
        self.db = db
        self.on_save = on_save
        self.geometry("560x480")
        self.transient(master)
        self.pid = db.current_profile_id

        ttk.Label(self, text=f"Дата: {d.isoformat()}",
                  font=("Arial", 11, "bold")).pack(anchor="w", padx=10, pady=6)

        self.tree = ttk.Treeview(self, columns=("name", "cal"),
                                 show="headings", height=12)
        self.tree.heading("name", text="Еда")
        self.tree.heading("cal", text="Количество калорий")
        self.tree.column("name", width=320)
        self.tree.column("cal", width=160, anchor="center")
        self.tree.pack(fill="both", expand=True, padx=10, pady=6)

        form = ttk.LabelFrame(self, text="Добавить запись", padding=6)
        form.pack(fill="x", padx=10, pady=4)
        ttk.Label(form, text="Еда:").pack(side="left")
        self.name_entry = ttk.Entry(form, width=22)
        self.name_entry.pack(side="left", padx=4)
        ttk.Label(form, text="Количество калорий:").pack(side="left")
        self.cal_entry = ttk.Entry(form, width=10)
        self.cal_entry.pack(side="left", padx=4)
        ttk.Button(form, text="Добавить",
                   command=self.add).pack(side="left", padx=6)

        self.sum_var = tk.StringVar()
        ttk.Label(self, textvariable=self.sum_var, font=("Arial", 12, "bold"),
                  foreground="#a33").pack(anchor="w", padx=10, pady=4)

        btns = ttk.Frame(self)
        btns.pack(fill="x", padx=10, pady=8)
        ttk.Button(btns, text="Удалить выбранное",
                   command=self.delete).pack(side="left")
        ttk.Button(btns, text="Закрыть", command=self.close).pack(side="right")

        self.bind("<Escape>", lambda e: self.close())
        self.load()

        self.lift()
        self.focus_force()
        self.grab_set()
        self.name_entry.focus_set()

    def load(self):
        for i in self.tree.get_children():
            self.tree.delete(i)
        rows = self.db.query(
            "SELECT id, name, calories FROM food "
            "WHERE profile_id=? AND date=? ORDER BY id",
            (self.pid, self.d.isoformat()))
        total = 0.0
        for rid, n, c in rows:
            self.tree.insert("", "end", iid=str(rid), values=(n, fmt(c)))
            total += c
        self.sum_var.set(f"Итого за день: {fmt(total)} ккал")

    def add(self):
        n = self.name_entry.get().strip()
        try:
            c = float(self.cal_entry.get().replace(",", "."))
        except ValueError:
            messagebox.showerror("Ошибка", "Введите корректное число калорий")
            return
        if not n:
            messagebox.showerror("Ошибка", "Введите название еды")
            return
        self.db.execute(
            "INSERT INTO food(profile_id,date,name,calories) VALUES (?,?,?,?)",
            (self.pid, self.d.isoformat(), n, c))
        self.name_entry.delete(0, "end")
        self.cal_entry.delete(0, "end")
        self.load()
        if self.on_save:
            self.on_save()

    def delete(self):
        sel = self.tree.selection()
        if not sel:
            return
        self.db.execute("DELETE FROM food WHERE id=? AND profile_id=?",
                        (int(sel[0]), self.pid))
        self.load()
        if self.on_save:
            self.on_save()

    def close(self):
        if self.on_save:
            self.on_save()
        self.destroy()
