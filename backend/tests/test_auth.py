from datetime import UTC, datetime, timedelta

import jwt
import pytest
from pydantic import ValidationError
from sqlalchemy import select

from app.api.deps import SESSION_COOKIE
from app.api.v1.auth import register_limiter
from app.core.config import Settings, get_settings
from app.database import Base
from app.models import HealthProfile, User

ASHA = {"full_name": "Asha Rao", "email": "asha@example.com", "password": "mango-lassi-42"}
LOGIN = {"email": ASHA["email"], "password": ASHA["password"]}


def register(client, **changes):
    return client.post("/api/v1/auth/register", json=ASHA | changes)


def session_user(client):
    return client.get("/api/v1/auth/session").json()["user"]


def test_register_logs_in_and_hashes_password(client, db):
    response = register(client, email="  Asha@Example.com ", full_name="  Asha   Rao ")
    assert response.status_code == 201
    assert response.json()["email"] == "asha@example.com"
    assert response.json()["full_name"] == "Asha Rao"
    assert response.json()["profile_complete"] is False
    assert "password" not in response.text
    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie and "path=/api" in cookie
    assert session_user(client)["email"] == "asha@example.com"
    stored = db.scalar(select(User.password_hash))
    assert stored.startswith("$argon2id$") and ASHA["password"] not in stored


def test_cookie_is_secure_in_production(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "environment", "production")
    assert "secure" in register(client).headers["set-cookie"].lower()


def test_duplicate_email_is_rejected(client):
    register(client)
    response = register(client, email="ASHA@example.com")
    assert response.status_code == 409
    assert "already exists" in response.json()["error"]["message"]


@pytest.mark.parametrize(
    ("field", "value"),
    [("email", "nope"), ("password", "short"), ("password", "x" * 129), ("full_name", "   "), ("full_name", "a\x00b")],
)
def test_register_validation(client, field, value):
    response = register(client, **{field: value})
    assert response.status_code == 422
    assert response.json()["error"]["details"][0]["field"] == f"body.{field}"


def test_login_and_logout_end_every_session(new_client):
    phone, laptop = new_client(), new_client()
    register(phone)
    assert laptop.post("/api/v1/auth/login", json=LOGIN).status_code == 200
    stolen = laptop.cookies[SESSION_COOKIE]
    assert laptop.post("/api/v1/auth/logout").status_code == 204
    assert SESSION_COOKIE not in laptop.cookies
    assert session_user(phone) is None
    laptop.cookies.set(SESSION_COOKIE, stolen)
    assert laptop.get("/api/v1/profile/me").status_code == 401
    assert phone.post("/api/v1/auth/login", json=LOGIN).status_code == 200
    assert session_user(phone)


def test_wrong_password_and_unknown_email_look_the_same(new_client):
    register(new_client())
    client = new_client()
    wrong = client.post("/api/v1/auth/login", json=LOGIN | {"password": "wrong-password"})
    unknown = client.post("/api/v1/auth/login", json=LOGIN | {"email": "no@example.com"})
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_inactive_user_loses_access(client, db):
    register(client)
    db.scalar(select(User)).is_active = False
    db.commit()
    assert session_user(client) is None
    assert client.post("/api/v1/auth/login", json=LOGIN).status_code == 401


def test_repeated_login_failures_are_limited(client):
    register(client)
    for _ in range(10):
        assert client.post("/api/v1/auth/login", json=LOGIN | {"password": "bad"}).status_code == 401
    blocked = client.post("/api/v1/auth/login", json=LOGIN)
    assert blocked.status_code == 429
    assert int(blocked.headers["retry-after"]) > 0


def token(client, secret=None, **changes):
    user = session_user(client)
    claims = {"sub": user["id"], "ver": 0, "exp": datetime.now(UTC) + timedelta(hours=1)} | changes
    return jwt.encode(claims, secret or get_settings().jwt_secret.get_secret_value(), algorithm="HS256")


@pytest.mark.parametrize(
    "changes",
    [{"exp": datetime(2020, 1, 1, tzinfo=UTC)}, {"secret": "f" * 40}, {"ver": 9}, {"ver": None}, {"sub": "not-an-id"}],
)
def test_bad_tokens_are_rejected(client, changes):
    register(client)
    good, bad = token(client), token(client, **changes)
    client.cookies.clear()
    for value, status in ((good, 200), (bad, 401), ("garbage", 401)):
        assert client.get("/api/v1/profile/me", headers={"Cookie": f"{SESSION_COOKIE}={value}"}).status_code == status


def test_other_websites_cannot_send_changes(client):
    register(client)
    evil = client.post("/api/v1/auth/logout", headers={"Origin": "https://evil.example"})
    assert evil.status_code == 403
    assert session_user(client)
    assert client.post("/api/v1/auth/logout", headers={"Origin": "http://localhost:5173"}).status_code == 204


def test_short_signing_secret_is_refused():
    with pytest.raises(ValidationError):
        Settings(jwt_secret="short")


def change(client, current=ASHA["password"], new="coconut-chutney-7"):
    return client.put("/api/v1/auth/password", json={"current_password": current, "new_password": new})


def test_changing_the_password_logs_out_other_devices(new_client):
    phone, laptop = new_client(), new_client()
    register(phone)
    laptop.post("/api/v1/auth/login", json=LOGIN)
    assert change(phone, current="wrong-password").status_code == 403
    assert change(phone, new="short").status_code == 422
    assert session_user(laptop)
    assert change(phone).status_code == 200
    assert session_user(phone) and session_user(laptop) is None
    assert laptop.post("/api/v1/auth/login", json=LOGIN).status_code == 401
    assert laptop.post("/api/v1/auth/login", json=LOGIN | {"password": "coconut-chutney-7"}).status_code == 200


def test_deleting_an_account_needs_the_password_and_removes_everything(client, db):
    register(client)
    assert client.post("/api/v1/auth/delete", json={"password": "wrong-password"}).status_code == 403
    assert session_user(client)
    assert client.post("/api/v1/auth/delete", json={"password": ASHA["password"]}).status_code == 204
    assert session_user(client) is None
    assert db.scalar(select(User)) is None and db.scalar(select(HealthProfile)) is None
    assert client.post("/api/v1/auth/login", json=LOGIN).status_code == 401
    assert register(client).status_code == 201


def test_every_personal_table_goes_with_the_account():
    kept = {"users", "food_items", "food_nutrients"}
    for table in Base.metadata.tables.values():
        parents = [fk for fk in table.foreign_keys if fk.column.table.name not in ("food_items",)]
        assert table.name in kept or any(fk.ondelete == "CASCADE" for fk in parents), table.name


def test_password_checks_and_sign_ups_are_limited(client, monkeypatch):
    register(client)
    for _ in range(10):
        assert change(client, current="wrong-password").status_code == 403
    assert change(client).status_code == 429
    assert client.post("/api/v1/auth/delete", json={"password": ASHA["password"]}).status_code == 429
    monkeypatch.setattr(register_limiter, "limit", 1)
    assert register(client, email="ravi@example.com").status_code == 429
