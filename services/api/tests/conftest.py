import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

os.environ["ENVIRONMENT"] = "test"
os.environ["DATABASE_URL"] = "postgresql+psycopg://scripty:scripty@localhost:5432/scripty_test"
os.environ["JWT_SECRET"] = "test-secret-not-for-production-use-32"
os.environ["QUEUE_BACKEND"] = "inline"
os.environ["STORAGE_BACKEND"] = "filesystem"
os.environ["EMAIL_BACKEND"] = "outbox"
os.environ["STORAGE_LOCAL_DIR"] = "/tmp/scripty-pytest-storage"
os.environ["REDIS_URL"] = "redis://localhost:6379/15"
os.environ["AUTO_MIGRATE"] = "false"
os.environ["COOKIE_SECURE"] = "false"
os.environ["API_URL"] = "http://127.0.0.1:8000"
os.environ["APP_URL"] = "http://localhost:3000"
os.environ["RUNTIME"] = "cpu"

API_DIR = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session", autouse=True)
def _migrate() -> None:
    from alembic.config import Config

    from alembic import command
    from scripty_api.settings import get_settings

    get_settings.cache_clear()
    config = Config(str(API_DIR / "alembic.ini"))
    command.upgrade(config, "head")


@pytest.fixture(autouse=True)
def _clean_state() -> Iterator[None]:
    from scripty_api.emailer import outbox

    outbox.messages.clear()
    yield
    outbox.messages.clear()
    from scripty_api.db.session import get_engine

    engine = get_engine()
    with engine.begin() as connection:
        rows = connection.execute(
            text(
                "SELECT tablename FROM pg_tables "
                "WHERE schemaname = 'public' AND tablename <> 'alembic_version'"
            )
        ).all()
        if rows:
            names = ", ".join(f'"{row[0]}"' for row in rows)
            connection.execute(text(f"TRUNCATE {names} RESTART IDENTITY CASCADE"))


@pytest.fixture
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[TestClient]:
    monkeypatch.setenv("STORAGE_LOCAL_DIR", str(tmp_path / "storage"))
    from scripty_api.db.session import reset_engine
    from scripty_api.main import create_app
    from scripty_api.settings import get_settings
    from scripty_api.storage import reset_storage

    get_settings.cache_clear()
    reset_storage()
    reset_engine()
    application = create_app()
    with TestClient(application) as test_client:
        yield test_client
    get_settings.cache_clear()
    reset_storage()
    reset_engine()
