import pytest
from alembic import command
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.database import SessionLocal, engine, get_db
from app.main import create_app
from app.models import User
from app.seed import seed_foods


def make_user(email="asha@example.com"):
    return User(email=email, password_hash="not-a-real-hash", full_name="Asha")


def test_health(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": "1.0.0"}


def test_ready_reports_database_and_revision(client):
    response = client.get("/api/v1/health/ready")
    assert response.status_code == 200
    assert response.json()["database"] == "connected"
    assert response.json()["schema_revision"]


def test_ready_is_503_when_database_is_down():
    app = create_app()
    dead = create_engine("postgresql+psycopg://x:x@127.0.0.1:1/x", connect_args={"connect_timeout": 2})

    def dead_db():
        with Session(dead) as session:
            yield session

    app.dependency_overrides[get_db] = dead_db
    response = TestClient(app).get("/api/v1/health/ready")
    assert response.status_code == 503
    assert response.json() == {"status": "unavailable", "database": "unreachable", "schema_revision": None}


def test_errors_share_one_shape(client):
    response = client.get("/api/v1/nope")
    assert response.status_code == 404
    assert response.json()["error"] == {"code": "http_404", "message": "Not Found", "details": []}


def test_validation_and_unexpected_errors_do_not_leak():
    app = create_app()

    @app.get("/number/{value}")
    def number(value: int):
        raise RuntimeError("secret detail")

    client = TestClient(app, raise_server_exceptions=False)
    invalid = client.get("/number/hunter2")
    assert invalid.status_code == 422
    assert invalid.json()["error"]["details"][0]["field"] == "path.value"
    assert "hunter2" not in invalid.text
    crashed = client.get("/number/1")
    assert crashed.status_code == 500
    assert "secret detail" not in crashed.text


@pytest.mark.parametrize(("origin", "allowed"), [("http://localhost:5173", True), ("https://evil.example", False)])
def test_cors(client, origin, allowed):
    response = client.get("/api/v1/health", headers={"Origin": origin})
    assert ("access-control-allow-origin" in response.headers) is allowed


@pytest.mark.parametrize("prefix", ["postgres://", "postgresql://", "postgresql+psycopg://"])
def test_hosted_database_urls_are_normalised(prefix):
    assert Settings(database_url=f"{prefix}u:p@host/db").database_url == "postgresql+psycopg://u:p@host/db"


def test_user_defaults(db):
    user = make_user()
    db.add(user)
    db.flush()
    db.refresh(user)
    assert user.id and user.is_active
    assert user.created_at.tzinfo is not None


def test_email_must_be_unique(db):
    db.add_all([make_user(), make_user()])
    with pytest.raises(IntegrityError):
        db.flush()


def test_email_must_be_lowercase(db):
    db.add(make_user("Asha@Example.com"))
    with pytest.raises(IntegrityError):
        db.flush()


def test_migrations_match_models_and_reverse(alembic_config):
    command.check(alembic_config)
    command.downgrade(alembic_config, "base")
    assert "users" not in inspect(engine).get_table_names()
    command.upgrade(alembic_config, "head")
    assert "users" in inspect(engine).get_table_names()
    with SessionLocal() as session:
        seed_foods(session)  # later tests need the foods back
