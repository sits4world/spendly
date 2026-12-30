from contextlib import closing

import pytest
from werkzeug.security import check_password_hash

from app import app
from database import db

VALID = {"name": "Asha", "email": "asha@example.com", "password": "secret123"}


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "test.db")
    db.init_db()
    return app.test_client()


def get_users():
    with closing(db.get_db()) as conn:
        return conn.execute("SELECT * FROM users").fetchall()


def test_success_saves_hashed_user_and_redirects(client):
    response = client.post("/register", data=VALID, follow_redirects=True)
    assert response.request.path == "/login"
    assert b"Account created" in response.data
    [user] = get_users()
    assert (user["name"], user["email"]) == ("Asha", "asha@example.com")
    assert user["password_hash"] != VALID["password"]
    assert check_password_hash(user["password_hash"], VALID["password"])


@pytest.mark.parametrize(
    "change, message",
    [
        ({"name": "   "}, b"enter your name"),
        ({"email": "nope"}, b"valid email"),
        ({"email": "a@b@c.com"}, b"valid email"),
        ({"password": "short12"}, b"at least 8"),
    ],
)
def test_invalid_input_rejected(client, change, message):
    response = client.post("/register", data={**VALID, **change})
    assert response.status_code == 400
    assert message in response.data
    assert get_users() == []


def test_missing_fields_rejected(client):
    assert client.post("/register", data={}).status_code == 400


def test_duplicate_email_rejected_and_input_kept(client):
    client.post("/register", data=VALID)
    response = client.post("/register", data={**VALID, "email": " ASHA@example.com "})
    assert response.status_code == 400
    assert b"already exists" in response.data
    assert b'value="Asha"' in response.data
    assert VALID["password"].encode() not in response.data
    assert len(get_users()) == 1


def test_form_page_loads_empty(client):
    response = client.get("/register")
    assert response.status_code == 200
    assert b'value=""' in response.data
