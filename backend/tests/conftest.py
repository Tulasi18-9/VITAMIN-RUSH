"""Tests use a separate PostgreSQL database (<name>_test), never the development one."""

import os
from pathlib import Path

import pytest
from sqlalchemy.engine import make_url

from app.core.config import Settings, get_settings

_url = make_url(Settings().database_url)
if not _url.database.endswith("_test"):
    _url = _url.set(database=f"{_url.database}_test")
os.environ["DATABASE_URL"] = _url.render_as_string(hide_password=False)
os.environ["ENVIRONMENT"] = "test"
os.environ["OLLAMA_URL"] = ""  # tests never talk to a real model
get_settings.cache_clear()

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.api.v1.assistant import chat_limiter  # noqa: E402
from app.api.v1.auth import login_limiter, register_limiter  # noqa: E402
from app.api.v1.foods import all_lookups, user_lookups  # noqa: E402
from app.api.v1.reports import upload_limiter  # noqa: E402
from app.api.v1.scanner import scan_limiter  # noqa: E402
from app.database import SessionLocal, engine, get_db  # noqa: E402
from app.main import create_app  # noqa: E402
from app.seed import seed_foods  # noqa: E402


@pytest.fixture(scope="session")
def alembic_config() -> Config:
    return Config(str(Path(__file__).resolve().parents[1] / "alembic.ini"))


@pytest.fixture(scope="session", autouse=True)
def migrated_database(alembic_config):
    assert engine.url.database.endswith("_test")
    command.upgrade(alembic_config, "head")
    with SessionLocal() as session:
        seed_foods(session)
    yield
    engine.dispose()


@pytest.fixture
def db():
    """Everything a test saves, even with commit(), is undone afterwards."""
    with engine.connect() as connection:
        transaction = connection.begin()
        with SessionLocal(bind=connection, join_transaction_mode="create_savepoint") as session:
            yield session
        transaction.rollback()


@pytest.fixture
def new_client(db):
    """Makes separate browsers that share the test's database session."""
    for limiter in (login_limiter, register_limiter, all_lookups, user_lookups, upload_limiter, chat_limiter, scan_limiter):
        limiter._attempts.clear()
    app = create_app()

    def fresh_db():
        db.expire_all()
        yield db

    app.dependency_overrides[get_db] = fresh_db
    return lambda: TestClient(app, raise_server_exceptions=False)


@pytest.fixture
def client(new_client):
    return new_client()
