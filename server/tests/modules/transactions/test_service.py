import uuid
from decimal import Decimal

import pytest
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.enums import AccountStatus, Role, TransactionStatus, TransactionType
from app.core.exceptions import AppError, InsufficientFundsError, NotFoundError
from app.modules.accounts.models import Account
from app.modules.accounts.service import AccountService
from app.modules.ledger.service import LedgerService
from app.modules.transactions.models import Transaction
from app.modules.transactions.schemas import CashOperation
from app.modules.transactions.service import TransactionService
from app.modules.users.models import User
from tests.factories import create_account, create_customer, create_user, fund_account


def setup_account(db: Session) -> tuple[Account, User]:
    account = create_account(db, create_customer(db).id)
    teller = create_user(db, Role.TELLER)
    return account, teller


def operation(
    account_id: uuid.UUID, amount: str, description: str = ""
) -> CashOperation:
    return CashOperation(
        account_id=account_id, amount=Decimal(amount), description=description
    )


def test_deposit_increases_balance_and_records_transaction(db: Session) -> None:
    account, teller = setup_account(db)

    transaction = TransactionService(db).deposit(
        operation(account.id, "100.00"), teller
    )

    assert account.balance == Decimal("100.00")
    assert transaction.transaction_type == TransactionType.DEPOSIT
    assert transaction.status == TransactionStatus.COMPLETED
    assert transaction.amount == Decimal("100.00")
    assert transaction.destination_account_id == account.id
    assert transaction.source_account_id is None
    assert transaction.created_by == teller.id
    assert transaction.description == "Deposit"


def test_deposit_is_linked_to_a_balanced_ledger_journal(db: Session) -> None:
    account, teller = setup_account(db)

    transaction = TransactionService(db).deposit(
        operation(account.id, "100.00"), teller
    )

    entries = LedgerService(db).list_journal(transaction.journal_id)
    assert len(entries) == 2
    assert sum(e.amount for e in entries if e.entry_type == "debit") == Decimal(
        "100.00"
    )
    assert sum(e.amount for e in entries if e.entry_type == "credit") == Decimal(
        "100.00"
    )


def test_withdrawal_decreases_balance(db: Session) -> None:
    account, teller = setup_account(db)
    fund_account(db, account, "100.00")

    transaction = TransactionService(db).withdraw(
        operation(account.id, "30.00", "ATM cash"), teller
    )

    assert account.balance == Decimal("70.00")
    assert transaction.transaction_type == TransactionType.WITHDRAWAL
    assert transaction.source_account_id == account.id
    assert transaction.destination_account_id is None
    assert transaction.description == "ATM cash"


def test_overdraft_is_rejected_and_nothing_is_saved(db: Session) -> None:
    account, teller = setup_account(db)
    fund_account(db, account, "50.00")
    service = TransactionService(db)

    with pytest.raises(InsufficientFundsError):
        service.withdraw(operation(account.id, "80.00"), teller)

    db.refresh(account)
    assert account.balance == Decimal("50.00")
    assert service.list_account_transactions(account.id) == []
    assert len(LedgerService(db).list_account_entries(account.id)) == 1


def test_withdrawing_the_exact_balance_is_allowed(db: Session) -> None:
    account, teller = setup_account(db)
    fund_account(db, account, "50.00")

    TransactionService(db).withdraw(operation(account.id, "50.00"), teller)

    assert account.balance == Decimal("0.00")


def test_frozen_account_rejects_deposit(db: Session) -> None:
    account, teller = setup_account(db)
    AccountService(db).set_status(account.id, AccountStatus.FROZEN)

    with pytest.raises(AppError):
        TransactionService(db).deposit(operation(account.id, "10.00"), teller)


def test_deposit_to_missing_account_is_rejected(db: Session) -> None:
    teller = create_user(db, Role.TELLER)

    with pytest.raises(NotFoundError):
        TransactionService(db).deposit(operation(uuid.uuid4(), "10.00"), teller)


def test_ledger_and_account_balance_agree_after_many_operations(db: Session) -> None:
    account, teller = setup_account(db)
    service = TransactionService(db)

    service.deposit(operation(account.id, "250.75"), teller)
    service.withdraw(operation(account.id, "50.25"), teller)
    service.deposit(operation(account.id, "0.50"), teller)
    db.refresh(account)

    assert account.balance == Decimal("201.00")
    assert LedgerService(db).ledger_balance(account.id) == account.balance


def test_list_account_transactions_returns_newest_first(db: Session) -> None:
    account, teller = setup_account(db)
    service = TransactionService(db)
    first = service.deposit(operation(account.id, "10.00"), teller)
    second = service.deposit(operation(account.id, "20.00"), teller)

    result = service.list_account_transactions(account.id)

    assert [t.id for t in result] == [second.id, first.id]


def test_get_missing_transaction_raises(db: Session) -> None:
    with pytest.raises(NotFoundError):
        TransactionService(db).get_transaction(uuid.uuid4())


def test_zero_and_negative_amounts_are_rejected_by_schema() -> None:
    with pytest.raises(ValidationError):
        operation(uuid.uuid4(), "0.00")
    with pytest.raises(ValidationError):
        operation(uuid.uuid4(), "-5.00")


def test_more_than_two_decimal_places_is_rejected_by_schema() -> None:
    with pytest.raises(ValidationError):
        operation(uuid.uuid4(), "10.005")


def test_database_rejects_a_transaction_to_the_same_account(db: Session) -> None:
    account, teller = setup_account(db)
    db.add(
        Transaction(
            transaction_type=TransactionType.TRANSFER,
            amount=Decimal("1.00"),
            source_account_id=account.id,
            destination_account_id=account.id,
            journal_id=uuid.uuid4(),
            created_by=teller.id,
        )
    )

    with pytest.raises(IntegrityError):
        db.flush()
