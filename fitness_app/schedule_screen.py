import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date

from fitness_app.widgets import NavMixin, build_nav, render_calendar, bind_double_click
from fitness_app.utils import fmt, day_colors


class ScheduleScreen(NavMixin, ttk.Frame):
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
        self.cal_frame = tk.Frame(self, bg="#dddddd")
        self.cal_frame.pack(fill="both", expand=True)

    def refresh(self):
        self.date_entry.delete(0, "end")
        self.date_entry.insert(0, self.current_date.isoformat())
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
        plans = self.db.query(
            "SELECT workout, amount FROM plan "
            "WHERE profile_id=? AND date=? ORDER BY id",
            (pid, d.isoformat()))
        actuals = self.db.query(
            "SELECT workout, amount FROM actual "
            "WHERE profile_id=? AND date=? ORDER BY id",
            (pid, d.isoformat()))

        max_lines = 40 if expanded else 3
        shown = 0
        for w, a in plans:
            if shown >= max_lines:
                tk.Label(cell, text="...", bg=bg, fg=fg,
                         font=("Arial", 8), anchor="w").pack(fill="x", padx=2)
                break
            tk.Label(cell, text=f"▶ {w}: {fmt(a)}", bg=bg, fg="#1a4d8f",
                     font=("Arial", 8), anchor="w").pack(fill="x", padx=2)
            shown += 1
        for w, a in actuals:
            if shown >= max_lines:
                break
            tk.Label(cell, text=f"✓ {w}: {fmt(a)}", bg=bg, fg="#1a7a1a",
                     font=("Arial", 8), anchor="w").pack(fill="x", padx=2)
            shown += 1
        if not plans and not actuals:
            tk.Label(cell, text="—", bg=bg, fg="#999999",
                     font=("Arial", 8), anchor="w").pack(fill="x", padx=2)

        bind_double_click(cell, lambda e, dd=d: self.open_actual(dd))

    def open_actual(self, d):
        ActualDialog(self, self.db, d, on_save=self.refresh)

class ActualDialog(tk.Toplevel):
    """Фактические тренировки за день."""

    def __init__(self, master, db, d, on_save=None):
        super().__init__(master)
        self.title(f"Фактические тренировки — {d.isoformat()}")
        self.d = d
        self.db = db
        self.on_save = on_save
        self.geometry("560x460")
        self.transient(master)
        self.pid = db.current_profile_id

        plans = db.query(
            "SELECT workout, amount FROM plan "
            "WHERE profile_id=? AND date=? ORDER BY id",
            (self.pid, d.isoformat()))
        plan_text = "План на день:\n" + (
            "\n".join(f"   • {w} — {fmt(a)}" for w, a in plans)
            if plans else "   (нет)")
        tk.Label(self, text=plan_text, justify="left", anchor="w",
                 font=("Arial", 10)).pack(fill="x", padx=10, pady=6)

        ttk.Label(self, text="Фактически выполнено:").pack(anchor="w", padx=10)
        self.tree = ttk.Treeview(self, columns=("workout", "amount"),
                                 show="headings", height=10)
        self.tree.heading("workout", text="Вид тренировки")
        self.tree.heading("amount", text="Количество")
        self.tree.column("workout", width=300)
        self.tree.column("amount", width=150, anchor="center")
        self.tree.pack(fill="both", expand=True, padx=10, pady=6)

        form = ttk.LabelFrame(self, text="Добавить фактическую тренировку",
                              padding=6)
        form.pack(fill="x", padx=10, pady=4)
        ttk.Label(form, text="Вид:").pack(side="left")
        self.w_entry = ttk.Entry(form, width=20)
        self.w_entry.pack(side="left", padx=4)
        ttk.Label(form, text="Количество:").pack(side="left")
        self.a_entry = ttk.Entry(form, width=10)
        self.a_entry.pack(side="left", padx=4)
        ttk.Button(form, text="Добавить",
                   command=self.add).pack(side="left", padx=6)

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
        self.w_entry.focus_set()

    def load(self):
        for i in self.tree.get_children():
            self.tree.delete(i)
        rows = self.db.query(
            "SELECT id, workout, amount FROM actual "
            "WHERE profile_id=? AND date=? ORDER BY id",
            (self.pid, self.d.isoformat()))
        for rid, w, a in rows:
            self.tree.insert("", "end", iid=str(rid), values=(w, fmt(a)))

    def add(self):
        w = self.w_entry.get().strip()
        try:
            a = float(self.a_entry.get().replace(",", "."))
        except ValueError:
            messagebox.showerror("Ошибка", "Введите корректное количество")
            return
        if not w:
            messagebox.showerror("Ошибка", "Введите вид тренировки")
            return
        self.db.execute(
            "INSERT INTO actual(profile_id,date,workout,amount) VALUES (?,?,?,?)",
            (self.pid, self.d.isoformat(), w, a))
        self.w_entry.delete(0, "end")
        self.a_entry.delete(0, "end")
        self.load()
        if self.on_save:
            self.on_save()

    def delete(self):
        sel = self.tree.selection()
        if not sel:
            return
        self.db.execute("DELETE FROM actual WHERE id=? AND profile_id=?",
                        (int(sel[0]), self.pid))
        self.load()
        if self.on_save:
            self.on_save()

    def close(self):
        if self.on_save:
            self.on_save()
        self.destroy()
