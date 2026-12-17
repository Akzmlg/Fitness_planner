import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

from .database import Database
from fitness_app.schedule_screen import ScheduleScreen
from fitness_app.plan_screen import PlanScreen
from fitness_app.calories_screen import CaloriesScreen
from fitness_app.personal_screen import PersonalScreen


class App(tk.Tk):
    """Главное окно: меню, переключатель профилей, контейнер экранов."""

    def __init__(self):
        super().__init__()
        self.geometry("1000x650")
        self.minsize(900, 650)

        self.db = Database()

        top = ttk.Frame(self, padding=(8, 6))
        top.pack(fill="x")

        # меню разделов
        menu = ttk.Frame(top)
        menu.pack(side="left")
        items = [
            ("schedule", "График"),
            ("plan", "План"),
            ("calories", "Учёт калорий"),
            ("personal", "Персональные данные"),
        ]
        for key, text in items:
            ttk.Button(menu, text=text, width=22,
                       command=lambda k=key: self.show(k)).pack(side="left", padx=3)

        # переключатель профилей
        prof = ttk.Frame(top)
        prof.pack(side="right")
        ttk.Label(prof, text="Профиль:").pack(side="left")
        self.profile_combo = ttk.Combobox(prof, width=18, state="readonly")
        self.profile_combo.pack(side="left", padx=4)
        self.profile_combo.bind("<<ComboboxSelected>>", self.on_profile_selected)
        ttk.Button(prof, text="Новый", width=9,
                   command=self.add_profile).pack(side="left", padx=2)
        ttk.Button(prof, text="Удалить", width=9,
                   command=self.delete_profile).pack(side="left", padx=2)

        self.profile_map = {}
        self.reload_profiles()

        self.container = ttk.Frame(self)
        self.container.pack(fill="both", expand=True)
        self.screens = {}

        self.show("schedule")
        self.update_title()

    # ---------- профили ----------
    def reload_profiles(self):
        rows = self.db.profiles()
        self.profile_map = {name: pid for pid, name in rows}
        names = list(self.profile_map.keys())
        self.profile_combo["values"] = names
        current = self.db.current_profile_name()
        if current in self.profile_map:
            self.profile_combo.set(current)
        elif names:
            self.profile_combo.set(names[0])

    def on_profile_selected(self, event=None):
        name = self.profile_combo.get()
        pid = self.profile_map.get(name)
        if pid is None or pid == self.db.current_profile_id:
            return
        self.db.set_current_profile(pid)
        self.refresh_all()
        self.update_title()

    def add_profile(self):
        name = simpledialog.askstring("Новый профиль", "Название профиля:",
                                      parent=self)
        if not name:
            return
        try:
            pid = self.db.create_profile(name)
        except ValueError as e:
            messagebox.showerror("Ошибка", str(e))
            return
        self.db.set_current_profile(pid)
        self.reload_profiles()
        self.refresh_all()
        self.update_title()

    def delete_profile(self):
        name = self.db.current_profile_name()
        if not messagebox.askyesno(
                "Удаление профиля",
                f"Удалить профиль «{name}» и все его данные?"):
            return
        try:
            self.db.delete_profile(self.db.current_profile_id)
        except ValueError as e:
            messagebox.showerror("Ошибка", str(e))
            return
        self.reload_profiles()
        self.refresh_all()
        self.update_title()

    def refresh_all(self):
        for scr in self.screens.values():
            if hasattr(scr, "refresh"):
                scr.refresh()

    def update_title(self):
        self.title(f"Фитнес-дневник — {self.db.current_profile_name()}")

    # ---------- экраны ----------
    def show(self, key):
        for w in self.container.winfo_children():
            w.pack_forget()

        if key not in self.screens:
            classes = {
                "schedule": ScheduleScreen,
                "plan": PlanScreen,
                "calories": CaloriesScreen,
                "personal": PersonalScreen,
            }
            self.screens[key] = classes[key](self.container, self, self.db)

        scr = self.screens[key]
        scr.pack(fill="both", expand=True)
        if hasattr(scr, "refresh"):
            scr.refresh()