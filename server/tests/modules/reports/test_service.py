import uuid
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy.orm import Session

from app.core.enums import EntryType, Role
from app.core.exceptions import AppError, NotFoundError
from app.modules.accounts.models import Account
from app.modules.reports.service import ReportService
from app.modules.transactions.schemas import CashOperation
from app.modules.transactions.service import TransactionService
from app.modules.users.models import User
from tests.factories import create_account, create_customer, create_user


def today() -> date:
    return datetime.now(UTC).date()


def op(account_id: uuid.UUID, amount: str) -> CashOperation:
    return CashOperation(account_id=account_id, amount=Decimal(amount))


def account_with_activity(db: Session) -> tuple[Account, User]:
    """An account with a deposit of 100.00 and a withdrawal of 30.00 today."""
    account = create_account(db, create_customer(db).id)
    teller = create_user(db, Role.TELLER)
    service = TransactionService(db)
    service.deposit(op(account.id, "100.00"), teller)
    service.withdraw(op(account.id, "30.00"), teller)
    return account, teller


def test_statement_for_today_adds_up(db: Session) -> None:
    account, teller = account_with_activity(db)

    statement = ReportService(db).account_statement(
        account.id, teller, today(), today()
    )

    summary = statement.summary
    assert summary.opening_balance == Decimal("0.00")
    assert summary.total_credits == Decimal("100.00")
    assert summary.total_debits == Decimal("30.00")
    assert summary.closing_balance == Decimal("70.00")
    assert summary.entry_count == 2
    assert statement.account_number == account.account_number


def test_closing_balance_matches_the_account_balance(db: Session) -> None:
    account, teller = account_with_activity(db)

    statement = ReportService(db).account_statement(
        account.id, teller, today() - timedelta(days=1), today()
    )

    db.refresh(account)
    assert statement.summary.closing_balance == account.balance


def test_entries_are_listed_oldest_first(db: Session) -> None:
    account, teller = account_with_activity(db)

    statement = ReportService(db).account_statement(
        account.id, teller, today(), today()
    )

    assert [e.entry_type for e in statement.entries] == [
        EntryType.CREDIT,
        EntryType.DEBIT,
    ]
    assert statement.entries[-1].balance_after == Decimal("70.00")


def test_a_past_range_is_empty_with_zero_balances(db: Session) -> None:
    account, teller = account_with_activity(db)
    yesterday = today() - timedelta(days=1)

    statement = ReportService(db).account_statement(
        account.id, teller, yesterday, yesterday
    )

    assert statement.entries == []
    assert statement.summary.opening_balance == Decimal("0.00")
    assert statement.summary.closing_balance == Decimal("0.00")


def test_a_future_range_opens_with_the_current_balance(db: Session) -> None:
    account, teller = account_with_activity(db)
    tomorrow = today() + timedelta(days=1)

    statement = ReportService(db).account_statement(
        account.id, teller, tomorrow, tomorrow
    )

    assert statement.entries == []
    assert statement.summary.opening_balance == Decimal("70.00")
    assert statement.summary.closing_balance == Decimal("70.00")


def test_pagination_only_limits_the_entry_list(db: Session) -> None:
    account, teller = account_with_activity(db)

    statement = ReportService(db).account_statement(
        account.id, teller, today(), today(), limit=1, offset=1
    )

    assert len(statement.entries) == 1
    assert statement.entries[0].entry_type == EntryType.DEBIT
    assert statement.summary.entry_count == 2
    assert statement.summary.closing_balance == Decimal("70.00")


def test_reversed_range_is_rejected(db: Session) -> None:
    account, teller = account_with_activity(db)

    with pytest.raises(AppError):
        ReportService(db).account_statement(
            account.id, teller, today(), today() - timedelta(days=1)
        )


def test_range_longer_than_a_year_is_rejected(db: Session) -> None:
    account, teller = account_with_activity(db)

    with pytest.raises(AppError):
        ReportService(db).account_statement(
            account.id, teller, today() - timedelta(days=400), today()
        )


def test_absurd_years_are_rejected(db: Session) -> None:
    account, teller = account_with_activity(db)

    with pytest.raises(AppError):
        ReportService(db).account_statement(
            account.id, teller, date(1999, 1, 1), date(1999, 1, 2)
        )
    with pytest.raises(AppError):
        ReportService(db).account_statement(
            account.id, teller, date(2100, 1, 1), date(9999, 12, 31)
        )


def test_missing_account_is_rejected(db: Session) -> None:
    teller = create_user(db, Role.TELLER)

    with pytest.raises(NotFoundError):
        ReportService(db).account_statement(uuid.uuid4(), teller, today(), today())


def test_customer_without_ownership_gets_not_found(db: Session) -> None:
    account, _ = account_with_activity(db)
    stranger = create_user(db, Role.CUSTOMER)

    with pytest.raises(NotFoundError):
        ReportService(db).account_statement(account.id, stranger, today(), today())
