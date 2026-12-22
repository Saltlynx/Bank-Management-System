import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from app.core.enums import AuditAction
from app.modules.audit.service import AuditService
from app.modules.ledger.service import LedgerService
from tests.factories import create_account, create_customer, fund_account


def test_database_refuses_to_edit_a_ledger_entry(db: Session) -> None:
    account = create_account(db, create_customer(db).id)
    fund_account(db, account, "10.00")
    entry = LedgerService(db).list_account_entries(account.id)[0]

    with pytest.raises(DBAPIError, match="append-only"):
        db.execute(
            text("UPDATE ledger_entries SET description = 'x' WHERE id = :id"),
            {"id": entry.id},
        )


def test_database_refuses_to_delete_a_ledger_entry(db: Session) -> None:
    account = create_account(db, create_customer(db).id)
    fund_account(db, account, "10.00")
    entry = LedgerService(db).list_account_entries(account.id)[0]

    with pytest.raises(DBAPIError, match="append-only"):
        db.execute(text("DELETE FROM ledger_entries WHERE id = :id"), {"id": entry.id})


def test_database_refuses_to_edit_or_delete_an_audit_row(db: Session) -> None:
    AuditService(db).record(AuditAction.LOGIN_FAILED, details={"email": "a@b.com"})
    db.flush()

    with pytest.raises(DBAPIError, match="append-only"):
        db.execute(text("UPDATE audit_logs SET action = 'x' WHERE action = 'x'"))
        db.execute(text("UPDATE audit_logs SET request_id = 'x'"))


def test_database_refuses_to_truncate_the_ledger(db: Session) -> None:
    with pytest.raises(DBAPIError, match="append-only"):
        db.execute(text("TRUNCATE ledger_entries"))
