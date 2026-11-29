"""Progreso transaccional por alumno; SQLite evita reescrituras parciales."""
import sqlite3
from pathlib import Path

class Progress:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        with sqlite3.connect(path) as db:
            db.execute("CREATE TABLE IF NOT EXISTS attempts (id INTEGER PRIMARY KEY, exercise TEXT NOT NULL, correct INTEGER NOT NULL, created TEXT DEFAULT CURRENT_TIMESTAMP)")

    def record(self, exercise: str, correct: bool):
        with sqlite3.connect(self.path) as db:
            db.execute("INSERT INTO attempts(exercise, correct) VALUES (?, ?)", (exercise, int(correct)))

    def summary(self):
        with sqlite3.connect(self.path) as db:
            return [dict(exercise=e, attempts=n, correct=c) for e, n, c in db.execute("SELECT exercise, COUNT(*), SUM(correct) FROM attempts GROUP BY exercise")]
