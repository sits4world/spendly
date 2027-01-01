import sqlite3
from contextlib import closing
from datetime import date

import pytest
from werkzeug.security import check_password_hash

from database import db


@pytest.fixture
def conn(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    db.init_db()
    with closing(db.get_db()) as connection:
        yield connection


def count(conn, table):
    return conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


def test_init_is_repeatable_and_keeps_data(conn):
    db.seed_db()
    db.init_db()
    assert count(conn, "users") == 1


def test_seed_runs_once_with_hashed_password(conn):
    db.seed_db()
    db.seed_db()
    assert count(conn, "users") == 1
    assert count(conn, "expenses") == 8
    user = conn.execute("SELECT * FROM users").fetchone()
    assert user["password_hash"] != "demo123"
    assert check_password_hash(user["password_hash"], "demo123")


def test_seed_covers_all_categories_in_current_month(conn):
    db.seed_db()
    rows = conn.execute("SELECT category, date FROM expenses").fetchall()
    assert {row["category"] for row in rows} == {
        "Food", "Transport", "Bills", "Health", "Entertainment", "Shopping", "Other"
    }
    this_month = date.today().strftime("%Y-%m")
    for row in rows:
        assert date.fromisoformat(row["date"]).isoformat() == row["date"]
        assert row["date"].startswith(this_month)


def test_foreign_keys_enforced(conn):
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO expenses (user_id, amount, category, date) "
            "VALUES (999, 10, 'Food', '2026-01-01')"
        )


def test_email_unique_ignoring_case(conn):
    db.seed_db()
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO users (name, email, password_hash) VALUES ('X', 'DEMO@spendly.com', 'x')"
        )


def test_deleting_user_deletes_expenses(conn):
    db.seed_db()
    conn.execute("DELETE FROM users")
    assert count(conn, "expenses") == 0
