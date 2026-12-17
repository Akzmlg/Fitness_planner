import sqlite3


DB_NAME = "fitness.db"


class Database:
    """Слой работы с SQLite. Поддерживает несколько профилей."""

    def __init__(self, path=DB_NAME):
        self.path = path
        self.init()
        self._current_profile_id = self._load_current_profile()

    def _conn(self):
        return sqlite3.connect(self.path)

    def query(self, sql, params=()):
        conn = self._conn()
        try:
            cur = conn.cursor()
            cur.execute(sql, params)
            return cur.fetchall()
        finally:
            conn.close()

    def execute(self, sql, params=()):
        conn = self._conn()
        try:
            cur = conn.cursor()
            cur.execute(sql, params)
            conn.commit()
            return cur.lastrowid
        finally:
            conn.close()

    def executemany(self, sql, seq):
        conn = self._conn()
        try:
            cur = conn.cursor()
            cur.executemany(sql, seq)
            conn.commit()
        finally:
            conn.close()

    # ---------- схема и миграция ----------
    def _table_exists(self, table):
        return bool(self.query(
            "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
            (table,)))

    def _columns(self, table):
        return [r[1] for r in self.query(f"PRAGMA table_info({table})")]

    def _create_personal(self):
        self.execute("""CREATE TABLE IF NOT EXISTS personal (
            id INTEGER PRIMARY KEY,
            profile_id INTEGER UNIQUE NOT NULL,
            height REAL, weight REAL, age INTEGER,
            gender TEXT, activity TEXT, goal TEXT
        )""")

    def init(self):
        # профили и метаданные
        self.execute("""CREATE TABLE IF NOT EXISTS profiles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE
        )""")
        self.execute("""CREATE TABLE IF NOT EXISTS meta (
            key TEXT PRIMARY KEY,
            value TEXT
        )""")

        # профиль по умолчанию
        rows = self.query("SELECT id FROM profiles ORDER BY id")
        if not rows:
            default_id = self.execute(
                "INSERT INTO profiles(name) VALUES ('Основной')")
        else:
            default_id = rows[0][0]

        # plan / fact / food
        for table in ("plan", "fact", "food"):
            if not self._table_exists(table):
                if table == "plan":
                    self.execute("""CREATE TABLE plan (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        profile_id INTEGER NOT NULL,
                        date TEXT NOT NULL,
                        workout TEXT NOT NULL,
                        amount REAL NOT NULL
                    )""")
                elif table == "fact":
                    self.execute("""CREATE TABLE fact (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        profile_id INTEGER NOT NULL,
                        date TEXT NOT NULL,
                        workout TEXT NOT NULL,
                        amount REAL NOT NULL
                    )""")
                else:
                    self.execute("""CREATE TABLE food (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        profile_id INTEGER NOT NULL,
                        date TEXT NOT NULL,
                        name TEXT NOT NULL,
                        calories REAL NOT NULL
                    )""")

        else:
            self._create_personal()

        # текущий профиль
        row = self.query("SELECT value FROM meta WHERE key='current_profile_id'")
        if not row:
            self.execute(
                "INSERT OR REPLACE INTO meta(key,value) VALUES ('current_profile_id',?)",
                (str(default_id),))

    # ---------- профили ----------
    def profiles(self):
        return self.query("SELECT id, name FROM profiles ORDER BY name")

    def create_profile(self, name):
        name = name.strip()
        if not name:
            raise ValueError("Пустое имя профиля")
        if self.query("SELECT 1 FROM profiles WHERE name=?", (name,)):
            raise ValueError("Профиль с таким именем уже существует")
        return self.execute("INSERT INTO profiles(name) VALUES (?)", (name,))

    def delete_profile(self, pid):
        count = self.query("SELECT COUNT(*) FROM profiles")[0][0]
        if count <= 1:
            raise ValueError("Нельзя удалить единственный профиль")
        self.execute("DELETE FROM plan WHERE profile_id=?", (pid,))
        self.execute("DELETE FROM fact WHERE profile_id=?", (pid,))
        self.execute("DELETE FROM food WHERE profile_id=?", (pid,))
        self.execute("DELETE FROM personal WHERE profile_id=?", (pid,))
        self.execute("DELETE FROM profiles WHERE id=?", (pid,))
        if self._current_profile_id == pid:
            first = self.query("SELECT id FROM profiles ORDER BY id LIMIT 1")[0][0]
            self.set_current_profile(first)

    def _load_current_profile(self):
        row = self.query("SELECT value FROM meta WHERE key='current_profile_id'")
        if row:
            try:
                pid = int(row[0][0])
                if self.query("SELECT 1 FROM profiles WHERE id=?", (pid,)):
                    return pid
            except (TypeError, ValueError):
                pass
        first = self.query("SELECT id FROM profiles ORDER BY id LIMIT 1")
        return first[0][0] if first else None

    @property
    def current_profile_id(self):
        return self._current_profile_id

    def set_current_profile(self, pid):
        self.execute(
            "INSERT OR REPLACE INTO meta(key,value) VALUES ('current_profile_id',?)",
            (str(pid),))
        self._current_profile_id = pid

    def current_profile_name(self):
        row = self.query("SELECT name FROM profiles WHERE id=?",
                         (self.current_profile_id,))
        return row[0][0] if row else "—"