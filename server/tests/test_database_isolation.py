from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.database import engine


def test_tests_use_the_test_database() -> None:
    assert engine.url.database == "bank_test"


def test_test_database_has_the_migrated_tables(db: Session) -> None:
    tables = set(
        db.scalars(text("SELECT tablename FROM pg_tables WHERE schemaname = 'public'"))
    )

    assert {"users", "customers", "accounts", "ledger_entries"} <= tables
    assert {"transactions", "idempotency_keys", "audit_logs"} <= tables
    assert "alembic_version" in tables
