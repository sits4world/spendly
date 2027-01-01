import sqlite3
from contextlib import closing
from datetime import date
from pathlib import Path

from werkzeug.security import generate_password_hash

DB_PATH = Path(__file__).resolve().parent.parent / "expense_tracker.db"


def get_db():
    """Return a SQLite connection. The caller is responsible for closing it."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    # SQLite leaves foreign keys off by default, and the setting is per connection.
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Create all tables. Safe to run repeatedly."""
    with closing(get_db()) as conn, conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                name          TEXT NOT NULL,
                email         TEXT NOT NULL UNIQUE COLLATE NOCASE,
                password_hash TEXT NOT NULL,
                created_at    TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS expenses (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER NOT NULL REFERENCES users (id) ON DELETE CASCADE,
                amount      REAL NOT NULL CHECK (amount > 0),
                category    TEXT NOT NULL,
                date        TEXT NOT NULL,  -- YYYY-MM-DD
                description TEXT,
                created_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_expenses_user_date ON expenses (user_id, date)"
        )


def seed_db():
    """Insert a demo user and sample expenses, only if there are no users yet."""
    # (day of the current month, amount, category, description)
    # Days stay at 28 or below so they exist in every month.
    samples = [
        (1, 999.00, "Bills", "Internet bill"),
        (4, 1240.50, "Food", "Weekly groceries"),
        (8, 2300.00, "Bills", "Electricity bill"),
        (11, 95.00, "Transport", "Auto to office"),
        (15, 650.00, "Health", "Pharmacy"),
        (19, 499.00, "Entertainment", "Movie tickets"),
        (23, 1799.00, "Shopping", "Running shoes"),
        (27, 350.00, "Other", "Birthday gift"),
    ]
    today = date.today()

    with closing(get_db()) as conn, conn:
        if conn.execute("SELECT 1 FROM users LIMIT 1").fetchone():
            return
        user_id = conn.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            ("Demo User", "demo@spendly.com", generate_password_hash("demo123")),
        ).lastrowid
        conn.executemany(
            "INSERT INTO expenses (user_id, amount, category, date, description) "
            "VALUES (?, ?, ?, ?, ?)",
            [
                (user_id, amount, category, today.replace(day=day).isoformat(), text)
                for day, amount, category, text in samples
            ],
        )
