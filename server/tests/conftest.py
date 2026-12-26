from collections.abc import Generator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.core.config import settings

SERVER_DIR = Path(__file__).resolve().parent.parent
TEST_DB_NAME = "bank_test"

# Point the whole app at the TEST database BEFORE anything creates an engine.
_dev_url = make_url(settings.DATABASE_URL)
_test_url = _dev_url.set(database=TEST_DB_NAME)
settings.DATABASE_URL = _test_url.render_as_string(hide_password=False)

from app.core.database import engine, get_db  # noqa: E402
from app.core.middleware import (  # noqa: E402
    activate_limiter,
    forgot_limiter,
    login_limiter,
    lookup_limiter,
    password_limiter,
    reset_limiter,
    step_up_limiter,
)
from app.integrations import email as email_sender  # noqa: E402
from app.main import app  # noqa: E402
from app.modules.notifications import channels  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def test_database() -> None:
    """Create the test database if needed, then build its tables with Alembic."""
    assert engine.url.database == TEST_DB_NAME, "Tests must never use the dev database"

    admin = create_engine(
        _dev_url.set(database="postgres"), isolation_level="AUTOCOMMIT"
    )
    with admin.connect() as connection:
        exists = connection.scalar(
            text("SELECT 1 FROM pg_database WHERE datname = :name"),
            {"name": TEST_DB_NAME},
        )
        if not exists:
            connection.execute(text(f'CREATE DATABASE "{TEST_DB_NAME}"'))
    admin.dispose()

    config = Config(str(SERVER_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(SERVER_DIR / "migrations"))
    command.upgrade(config, "head")


@pytest.fixture
def db() -> Generator[Session, None, None]:
    """A session whose changes are rolled back after each test."""
    connection = engine.connect()
    transaction = connection.begin()
    session = Session(
        bind=connection,
        join_transaction_mode="create_savepoint",
        autoflush=False,
    )
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture
def client(db: Session) -> Generator[TestClient, None, None]:
    """A test client that uses the rolled-back session."""
    app.dependency_overrides[get_db] = lambda: db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture(autouse=True)
def reset_rate_limits() -> None:
    """Every test starts with fresh rate-limit counters."""
    login_limiter.reset()
    lookup_limiter.reset()
    password_limiter.reset()
    forgot_limiter.reset()
    reset_limiter.reset()
    activate_limiter.reset()
    step_up_limiter.reset()


@pytest.fixture(autouse=True)
def outbox(monkeypatch: pytest.MonkeyPatch) -> list[tuple[str, str, str]]:
    """No test sends real email. Messages land here as (to, subject, body)."""
    sent: list[tuple[str, str, str]] = []
    monkeypatch.setattr(
        email_sender,
        "send_email",
        lambda to, subject, body: sent.append((to, subject, body)),
    )
    return sent


@pytest.fixture(autouse=True)
def synchronous_channels(monkeypatch: pytest.MonkeyPatch) -> None:
    """Run email and SMS jobs right away, so tests can look at the outbox."""
    monkeypatch.setattr(channels, "run_in_background", lambda fn, *args: fn(*args))
