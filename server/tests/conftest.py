from collections.abc import Generator

import pytest
from sqlalchemy.orm import Session

from app.core.database import engine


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
