import calendar
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date, timedelta

from fitness_app.widgets import NavMixin, build_nav
from fitness_app.utils import fmt


class PlanScreen(NavMixin, ttk.Frame):
    """План тренировок: таблица, добавление, повтор, копирование дня."""

    def __init__(self, parent, app, db):
        super().__init__(parent, padding=8)
        self.app = app
        self.db = db
        self.view_mode = tk.StringVar(value="day")
        self.current_date = date.today()
        self._build()
        self.refresh()

    def _build(self):
        build_nav(self, self).pack(fill="x", pady=(0, 8))

        cols = ("date", "workout", "amount")
        self.tree = ttk.Treeview(self, columns=cols, show="headings", height=14)
        self.tree.heading("date", text="Дата")
        self.tree.heading("workout", text="Вид тренировки")
        self.tree.heading("amount", text="Количество")
        self.tree.column("date", width=130, anchor="center")
        self.tree.column("workout", width=380)
        self.tree.column("amount", width=140, anchor="center")
        self.tree.pack(fill="both", expand=True)
        self.tree.bind("<Double-1>", lambda e: self.on_edit())

        btns = ttk.Frame(self)
        btns.pack(fill="x", pady=6)
        ttk.Button(btns, text="Изменить выбранное",
                   command=self.on_edit).pack(side="left")
        ttk.Button(btns, text="Удалить выбранное",
                   command=self.delete).pack(side="left", padx=6)
        ttk.Button(btns, text="Копировать день...",
                   command=self.copy_day).pack(side="left", padx=6)

        form = ttk.LabelFrame(self, text="Добавить запись в план", padding=6)
        form.pack(fill="x", pady=6)

        ttk.Label(form, text="Дата начала:").grid(row=0, column=0,
                                                 sticky="w", padx=(6, 2))
        self.form_date = ttk.Entry(form, width=12)
        self.form_date.grid(row=0, column=1, sticky="w")
        ttk.Label(form, text="Вид тренировки:").grid(row=0, column=2,
                                                    sticky="w", padx=(12, 2))
        self.form_workout = ttk.Entry(form, width=22)
        self.form_workout.grid(row=0, column=3, sticky="w")
        ttk.Label(form, text="Количество:").grid(row=0, column=4,
                                                sticky="w", padx=(12, 2))
        self.form_amount = ttk.Entry(form, width=10)
        self.form_amount.grid(row=0, column=5, sticky="w")

        self.repeat_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(form, text="Повторять",
                        variable=self.repeat_var,
                        command=self._toggle_repeat).grid(
            row=1, column=0, sticky="w", pady=(8, 0))

        ttk.Label(form, text="Дата окончания:").grid(
            row=1, column=1, sticky="e", pady=(8, 0))
        self.form_end = ttk.Entry(form, width=12)
        self.form_end.grid(row=1, column=2, sticky="w", pady=(8, 0))

        self.repeat_mode = tk.StringVar(value="weekdays")
        self.weekday_vars = []
        wd_frame = ttk.Frame(form)
        wd_frame.grid(row=1, column=3, columnspan=3, sticky="w", pady=(8, 0))
        ttk.Radiobutton(wd_frame, text="", variable=self.repeat_mode,
                        value="weekdays").pack(side="left")
        for i, dn in enumerate(["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]):
            var = tk.BooleanVar(value=False)
            self.weekday_vars.append(var)

            ttk.Checkbutton(wd_frame, text=dn, variable=var,
                            width=3).pack(side="left")

        ttk.Radiobutton(form, text="Каждые N дней",
                        variable=self.repeat_mode,
                        value="every_n").grid(row=2, column=0,
                                              sticky="w", pady=(4, 0))
        self.every_n = ttk.Spinbox(form, from_=1, to=365, width=6)
        self.every_n.set(1)
        self.every_n.grid(row=2, column=1, sticky="w", pady=(4, 0))

        self.repeat_widgets = [self.form_end, self.every_n] + \
            [w for w in wd_frame.winfo_children()]
        self._toggle_repeat()

        ttk.Button(form, text="Добавить",
                   command=self.add).grid(row=3, column=0, columnspan=2,
                                          sticky="w", pady=8, padx=6)

    def _toggle_repeat(self):
        state = "normal" if self.repeat_var.get() else "disabled"
        for w in self.repeat_widgets:
            try:
                w.configure(state=state)
            except tk.TclError:
                pass

    def refresh(self):
        self.date_entry.delete(0, "end")
        self.date_entry.insert(0, self.current_date.isoformat())

        mode = self.view_mode.get()
        if mode == "day":
            start = end = self.current_date
        elif mode == "week":
            start = self.current_date - timedelta(days=self.current_date.weekday())
            end = start + timedelta(days=6)
        else:
            start = self.current_date.replace(day=1)
            end = self.current_date.replace(
                day=calendar.monthrange(self.current_date.year,
                                        self.current_date.month)[1])

        for i in self.tree.get_children():
            self.tree.delete(i)
        pid = self.db.current_profile_id
        rows = self.db.query(
            """SELECT id, date, workout, amount FROM plan
               WHERE profile_id=? AND date BETWEEN ? AND ?
               ORDER BY date, id""",
            (pid, start.isoformat(), end.isoformat()))
        for rid, ds, w, a in rows:
            self.tree.insert("", "end", iid=str(rid), values=(ds, w, fmt(a)))

        self.form_date.delete(0, "end")
        self.form_date.insert(0, self.current_date.isoformat())
        if not self.form_end.get().strip():
            self.form_end.insert(0, self.current_date.isoformat())

    def add(self):
        try:
            start = date.fromisoformat(self.form_date.get().strip())
            a = float(self.form_amount.get().replace(",", "."))
        except ValueError:
            messagebox.showerror("Ошибка", "Проверьте дату и количество")
            return
        w = self.form_workout.get().strip()
        if not w:
            messagebox.showerror("Ошибка", "Введите вид тренировки")
            return
        pid = self.db.current_profile_id

        if not self.repeat_var.get():
            self.db.execute(
                "INSERT INTO plan(profile_id,date,workout,amount) VALUES (?,?,?,?)",
                (pid, start.isoformat(), w, a))
        else:
            try:
                end = date.fromisoformat(self.form_end.get().strip())
            except ValueError:
                messagebox.showerror("Ошибка", "Введите дату окончания")
                return
            if end < start:
                messagebox.showerror("Ошибка",
                                     "Дата окончания раньше даты начала")
                return

            records = []
            if self.repeat_mode.get() == "weekdays":
                selected = {i for i, v in enumerate(self.weekday_vars)
                            if v.get()}
                if not selected:
                    messagebox.showerror("Ошибка",
                                         "Выберите хотя бы один день недели")
                    return
                d = start
                while d <= end:
                    if d.weekday() in selected:
                        records.append((pid, d.isoformat(), w, a))
                    d += timedelta(days=1)
            else:
                try:
                    n = int(self.every_n.get())
                except ValueError:
                    messagebox.showerror("Ошибка", "Введите N")
                    return
                if n < 1:
                    messagebox.showerror("Ошибка", "N должно быть >= 1")
                    return
                offset = 0
                d = start
                while d <= end:
                    if offset % n == 0:
                        records.append((pid, d.isoformat(), w, a))
                    offset += 1
                    d += timedelta(days=1)

            if not records:
                messagebox.showinfo("Повтор",
                                    "Нет дат, подходящих под условие")
                return
            self.db.executemany(
                "INSERT INTO plan(profile_id,date,workout,amount) VALUES (?,?,?,?)",
                records)

        self.form_workout.delete(0, "end")
        self.form_amount.delete(0, "end")
        self.refresh()

    def on_edit(self):
        sel = self.tree.selection()
        if not sel:
            return
        rid = int(sel[0])
        pid = self.db.current_profile_id
        row = self.db.query(
            "SELECT date, workout, amount FROM plan "
            "WHERE id=? AND profile_id=?", (rid, pid))
        if not row:
            return
        PlanEditDialog(self, self.db, rid, *row[0], on_save=self.refresh)

    def delete(self):
        sel = self.tree.selection()
        if not sel:
            return
        if not messagebox.askyesno("Удаление",
                                   "Удалить выбранную запись плана?"):
            return
        self.db.execute("DELETE FROM plan WHERE id=? AND profile_id=?",
                        (int(sel[0]), self.db.current_profile_id))
        self.refresh()

    def copy_day(self):
        CopyDayDialog(self, self.db, self.current_date, on_save=self.refresh)


class PlanEditDialog(tk.Toplevel):
    """Редактирование записи плана."""

    def __init__(self, master, db, rid, ds, workout, amount, on_save=None):
        super().__init__(master)
        self.title("Редактирование записи плана")
        self.rid = rid
        self.db = db
        self.on_save = on_save
        self.geometry("380x220")
        self.transient(master)

        frm = ttk.Frame(self, padding=12)
        frm.pack(fill="both", expand=True)

        ttk.Label(frm, text="Дата (ГГГГ-ММ-ДД):").grid(row=0, column=0,
                                                     sticky="w", pady=4)
        self.date_var = tk.StringVar(value=ds)
        self.date_entry = ttk.Entry(frm, textvariable=self.date_var)
        self.date_entry.grid(row=0, column=1, sticky="ew", pady=4)

        ttk.Label(frm, text="Вид тренировки:").grid(row=1, column=0,
                                                   sticky="w", pady=4)
        self.w_var = tk.StringVar(value=workout)
        ttk.Entry(frm, textvariable=self.w_var).grid(row=1, column=1,
                                                     sticky="ew", pady=4)

        ttk.Label(frm, text="Количество:").grid(row=2, column=0,
                                               sticky="w", pady=4)
        self.a_var = tk.StringVar(value=fmt(amount))
        ttk.Entry(frm, textvariable=self.a_var).grid(row=2, column=1,
                                                     sticky="ew", pady=4)

        frm.grid_columnconfigure(1, weight=1)

        btns = ttk.Frame(frm)
        btns.grid(row=3, column=0, columnspan=2, pady=12)
        ttk.Button(btns, text="Сохранить",
                   command=self.save).pack(side="left", padx=6)
        ttk.Button(btns, text="Отмена",
                   command=self.destroy).pack(side="left", padx=6)

        self.bind("<Escape>", lambda e: self.destroy())
        self.lift()
        self.focus_force()
        self.grab_set()
        self.date_entry.focus_set()

    def save(self):
        try:
            d = date.fromisoformat(self.date_var.get().strip())
            a = float(self.a_var.get().replace(",", "."))
        except ValueError:
            messagebox.showerror("Ошибка", "Проверьте дату и количество")
            return
        w = self.w_var.get().strip()
        if not w:
            messagebox.showerror("Ошибка", "Введите вид тренировки")
            return
        self.db.execute(
            "UPDATE plan SET date=?, workout=?, amount=? "
            "WHERE id=? AND profile_id=?",
            (d.isoformat(), w, a, self.rid, self.db.current_profile_id))
        if self.on_save:
            self.on_save()
        self.destroy()


class CopyDayDialog(tk.Toplevel):
    """Копирование плана одного дня в другой."""

    def __init__(self, master, db, default_date, on_save=None):
        super().__init__(master)
        self.title("Копировать день плана")
        self.db = db
        self.on_save = on_save
        self.geometry("420x260")
        self.transient(master)

        frm = ttk.Frame(self, padding=12)
        frm.pack(fill="both", expand=True)

        ttk.Label(frm, text="Из дня (ГГГГ-ММ-ДД):").grid(
            row=0, column=0, sticky="w", pady=4)
        self.source_var = tk.StringVar(value=default_date.isoformat())
        self.source_entry = ttk.Entry(frm, textvariable=self.source_var)
        self.source_entry.grid(row=0, column=1, sticky="ew", pady=4)

        ttk.Label(frm, text="В день (ГГГГ-ММ-ДД):").grid(
            row=1, column=0, sticky="w", pady=4)
        self.target_var = tk.StringVar(
            value=(default_date + timedelta(days=7)).isoformat())
        ttk.Entry(frm, textvariable=self.target_var).grid(
            row=1, column=1, sticky="ew", pady=4)

        self.clear_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(frm, text="Очистить целевой день перед копированием",
                        variable=self.clear_var).grid(
            row=2, column=0, columnspan=2, sticky="w", pady=8)

        frm.grid_columnconfigure(1, weight=1)

        btns = ttk.Frame(frm)
        btns.grid(row=3, column=0, columnspan=2, pady=10)
        ttk.Button(btns, text="Копировать",
                   command=self.copy).pack(side="left", padx=6)
        ttk.Button(btns, text="Отмена",
                   command=self.destroy).pack(side="left", padx=6)

        self.bind("<Escape>", lambda e: self.destroy())
        self.lift()
        self.focus_force()
        self.grab_set()
        self.source_entry.focus_set()

    def copy(self):
        try:
            src = date.fromisoformat(self.source_var.get().strip())
            tgt = date.fromisoformat(self.target_var.get().strip())
        except ValueError:
            messagebox.showerror("Ошибка", "Проверьте даты")
            return
        pid = self.db.current_profile_id
        rows = self.db.query(
            "SELECT workout, amount FROM plan "
            "WHERE profile_id=? AND date=? ORDER BY id",
            (pid, src.isoformat()))
        if not rows:
            messagebox.showinfo("Копирование",
                                "В исходном дне нет записей плана")
            return
        if self.clear_var.get():
            self.db.execute(
                "DELETE FROM plan WHERE profile_id=? AND date=?",
                (pid, tgt.isoformat()))
        self.db.executemany(
            "INSERT INTO plan(profile_id,date,workout,amount) VALUES (?,?,?,?)",
            [(pid, tgt.isoformat(), w, a) for w, a in rows])
        if self.on_save:
            self.on_save()
        self.destroy()