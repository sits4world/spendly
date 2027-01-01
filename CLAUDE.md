# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Spendly is a Flask + SQLite expense tracker with server-rendered Jinja templates and vanilla JS/CSS (no build step, no linter configured). Amounts are in rupees (₹).

## Commands

Use the project's virtualenv in `venv/` (Windows layout); the system Python may not have the dependencies.

```
venv\Scripts\python.exe -m pip install -r requirements.txt
venv\Scripts\python.exe app.py                      # http://127.0.0.1:5001, debug mode
venv\Scripts\python.exe -m pytest                   # all tests
venv\Scripts\python.exe -m pytest tests/test_register.py::test_missing_fields_rejected
```

Run tests with `python -m pytest`, not bare `pytest`: there is no `conftest.py` or pytest config, so `-m` is what puts the repo root on the import path.

## Project status

The app is built in numbered steps. Registration works, but there is no authentication yet:

- `/login` accepts GET only, although its form POSTs to `/login` (so submitting returns 405).
- `/logout`, `/profile` and `/expenses/...` are placeholder routes in `app.py` returning "coming in Step N" strings.
- The `expenses` table exists and is seeded, but no route reads or writes it.

## Architecture

- All routes live in `app.py`; all database access goes through `get_db()` in `database/db.py`, using raw SQL (no ORM).
- `get_db()` returns a new connection that the caller must close, with `sqlite3.Row` rows and foreign keys enabled (SQLite needs this per connection). Use `with closing(get_db()) as conn, conn:` for writes: `closing` closes the connection, and the second `conn` commits or rolls back.
- `init_db()` and `seed_db()` run only under `python app.py`, not on import, so `flask run` does not create the tables. `init_db()` uses `CREATE TABLE IF NOT EXISTS`, so schema changes do not reach an existing `expense_tracker.db` (gitignored); there are no migrations.
- `seed_db()` adds a demo user (`demo@spendly.com` / `demo123`) and sample expenses dated in the current month, only when there are no users.
- Constraints live in the schema and routes rely on them: `/register` detects duplicate emails by catching `IntegrityError` from the case-insensitive UNIQUE column rather than querying first.
- Form errors re-render the template with `error` and the submitted values (never the password) and status 400; success flashes a message and redirects.
- Expense dates are stored as `YYYY-MM-DD` text.

## Tests

Tests must not touch the real database. Fixtures monkeypatch `database.db.DB_PATH` to a `tmp_path` file and then call `init_db()`; this works because `get_db()` reads `DB_PATH` on each call.

## Frontend

- Every page extends `templates/base.html` (navbar and footer; blocks `title`, `head`, `content`, `scripts`).
- `static/css/style.css` is global and defines the theme as CSS variables in `:root`; use those rather than hard-coded colours and fonts. `static/css/landing.css` is loaded only by `landing.html`, via the `head` block. The `.hero*` and `.mock-*` rules in `style.css` are left over from the old hero and unused.
- `terms.html` and `privacy.html` share the `.legal*` styles. The privacy policy describes what the app actually stores and which third parties it loads (Google Fonts, YouTube), so update it when either changes.
- The landing page's video modal takes its URL from `data-video-src` on the `<dialog>` and needs the YouTube `/embed/` form. The iframe is created on open and removed on `close`, which is what stops playback.
