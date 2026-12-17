import tkinter as tk
from tkinter import ttk, messagebox

from fitness_app.utils import fmt


class PersonalScreen(ttk.Frame):
    def __init__(self, parent, app, db):
        super().__init__(parent, padding=15)
        self.app = app
        self.db = db
        self._build()
        self.refresh()

    def _build(self):
        frm = ttk.LabelFrame(self, text="Персональные данные", padding=10)
        frm.pack(anchor="nw", fill="x")

        self.height_var = tk.StringVar()
        self.weight_var = tk.StringVar()
        self.age_var = tk.StringVar()
        self.gender_var = tk.StringVar(value="Мужской")
        self.activity_var = tk.StringVar(value="Средняя")
        self.goal_var = tk.StringVar(value="Поддержание")

        rows = [
            ("Рост, см:", ttk.Entry(frm, textvariable=self.height_var, width=15)),
            ("Вес, кг:", ttk.Entry(frm, textvariable=self.weight_var, width=15)),
            ("Возраст, лет:", ttk.Entry(frm, textvariable=self.age_var, width=15)),
            ("Пол:", ttk.Combobox(frm, textvariable=self.gender_var,
                                  values=["Мужской", "Женский"],
                                  state="readonly", width=12)),
            ("Активность:", ttk.Combobox(frm, textvariable=self.activity_var,
                                         values=["Минимальная", "Низкая",
                                                 "Средняя", "Высокая"],
                                         state="readonly", width=12)),
            ("Цель:", ttk.Combobox(frm, textvariable=self.goal_var,
                                   values=["Похудение", "Поддержание",
                                           "Набор массы"],
                                   state="readonly", width=14)),
        ]
        for i, (lbl, w) in enumerate(rows):
            ttk.Label(frm, text=lbl).grid(row=i, column=0, sticky="w",
                                          pady=4, padx=(0, 10))
            w.grid(row=i, column=1, sticky="w", pady=4)

        ttk.Button(frm, text="Вычислить и сохранить",
                   command=self.compute).grid(row=len(rows), column=0,
                                              columnspan=2, pady=12)

        self.result = tk.Text(self, height=14, width=78,
                              font=("Consolas", 10))
        self.result.pack(anchor="nw", pady=10)
        self.result.configure(state="disabled")

    def refresh(self):
        pid = self.db.current_profile_id
        row = self.db.query(
            "SELECT height, weight, age, gender, activity, goal "
            "FROM personal WHERE profile_id=?", (pid,))
        if row:
            h, w, a, g, act, goal = row[0]
            self.height_var.set("" if h is None else fmt(h))
            self.weight_var.set("" if w is None else fmt(w))
            self.age_var.set("" if a is None else str(int(a)))
            self.gender_var.set(g or "Мужской")
            self.activity_var.set(act or "Средняя")
            self.goal_var.set(goal or "Поддержание")
        else:
            self.height_var.set("")
            self.weight_var.set("")
            self.age_var.set("")
            self.gender_var.set("Мужской")
            self.activity_var.set("Средняя")
            self.goal_var.set("Поддержание")
        if self.height_var.get().strip() and self.weight_var.get().strip():
            self._calc_and_display(save=False)

    def compute(self):
        self._calc_and_display(save=True)

    def _calc_and_display(self, save):
        try:
            h = float(self.height_var.get().replace(",", "."))
            w = float(self.weight_var.get().replace(",", "."))
            age_txt = self.age_var.get().strip()
            age = int(float(age_txt.replace(",", "."))) if age_txt else 30
        except ValueError:
            if save:
                messagebox.showerror("Ошибка",
                                     "Проверьте рост, вес и возраст")
            return
        if h <= 0 or w <= 0:
            if save:
                messagebox.showerror("Ошибка",
                                     "Рост и вес должны быть положительными")
            return

        gender = self.gender_var.get()
        activity = self.activity_var.get()
        goal = self.goal_var.get()

        bmi = w / (h / 100) ** 2
        if bmi < 18.5:
            cat = "недостаточная масса"
        elif bmi < 25:
            cat = "норма"
        elif bmi < 30:
            cat = "избыточная масса"
        else:
            cat = "ожирение"

        if gender == "Мужской":
            bmr = 10 * w + 6.25 * h - 5 * age + 5
        else:
            bmr = 10 * w + 6.25 * h - 5 * age - 161

        factors = {"Минимальная": 1.2, "Низкая": 1.375,
                   "Средняя": 1.55, "Высокая": 1.725}
        maintenance = bmr * factors.get(activity, 1.55)
        loss = maintenance - 400
        if loss < bmr * 1.05:
            loss = bmr * 1.05

        lines = [
            f"ИМТ: {bmi:.1f}  ({cat})",
            f"Базовый метаболизм (BMR):        {bmr:.0f} ккал/день",
            f"Калории для поддержания веса:    {maintenance:.0f} ккал/день",
            f"Калории для плавного снижения:   {loss:.0f} ккал/день",
            "",
            f"Пол: {gender}   Возраст: {age}   Активность: {activity}",
            f"Цель: {goal}",
        ]
        if goal == "Похудение":
            lines.append("Рекомендация: дефицит 300–500 ккал/день, "
                         "достаточно белка и движения.")
        elif goal == "Набор массы":
            lines.append("Рекомендация: профицит 200–400 ккал/день, "
                         "акцент на белке.")
        else:
            lines.append("Рекомендация: придерживайтесь текущего рациона.")

        self.result.configure(state="normal")
        self.result.delete("1.0", "end")
        self.result.insert("1.0", "\n".join(lines))
        self.result.configure(state="disabled")

        if save:
            pid = self.db.current_profile_id
            self.db.execute(
                """INSERT OR REPLACE INTO personal
                   (id, profile_id, height, weight, age, gender, activity, goal)
                   VALUES (?,?,?,?,?,?,?,?)""",
                (pid, pid, h, w, age, gender, activity, goal))