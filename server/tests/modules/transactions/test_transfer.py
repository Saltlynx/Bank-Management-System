import uuid
from decimal import Decimal

import pytest
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.enums import AccountStatus, Role, TransactionType
from app.core.exceptions import AppError, InsufficientFundsError, NotFoundError
from app.modules.accounts.models import Account
from app.modules.accounts.service import AccountService
from app.modules.ledger.service import LedgerService
from app.modules.transactions.schemas import TransferCreate
from app.modules.transactions.service import TransactionService
from app.modules.users.models import User
from tests.factories import create_account, create_customer, create_user, fund_account


def setup_pair(db: Session) -> tuple[Account, Account, User]:
    sender = create_account(db, create_customer(db, national_id="ET1111111").id)
    receiver = create_account(db, create_customer(db, national_id="ET2222222").id)
    teller = create_user(db, Role.TELLER)
    return sender, receiver, teller


def transfer_data(
    source: uuid.UUID, destination: uuid.UUID, amount: str
) -> TransferCreate:
    return TransferCreate(
        source_account_id=source,
        destination_account_id=destination,
        amount=Decimal(amount),
    )


def test_transfer_moves_money_and_records_transaction(db: Session) -> None:
    sender, receiver, teller = setup_pair(db)
    fund_account(db, sender, "100.00")

    transaction = TransactionService(db).transfer(
        transfer_data(sender.id, receiver.id, "40.00"), teller
    )

    assert sender.balance == Decimal("60.00")
    assert receiver.balance == Decimal("40.00")
    assert transaction.transaction_type == TransactionType.TRANSFER
    assert transaction.source_account_id == sender.id
    assert transaction.destination_account_id == receiver.id
    assert transaction.description == "Transfer"


def test_transfer_creates_a_balanced_journal(db: Session) -> None:
    sender, receiver, teller = setup_pair(db)
    fund_account(db, sender, "100.00")

    transaction = TransactionService(db).transfer(
        transfer_data(sender.id, receiver.id, "40.00"), teller
    )

    entries = LedgerService(db).list_journal(transaction.journal_id)
    assert {e.account_id for e in entries} == {sender.id, receiver.id}
    assert {e.amount for e in entries} == {Decimal("40.00")}


def test_transfer_with_insufficient_funds_changes_nothing(db: Session) -> None:
    sender, receiver, teller = setup_pair(db)
    fund_account(db, sender, "30.00")
    service = TransactionService(db)

    with pytest.raises(InsufficientFundsError):
        service.transfer(transfer_data(sender.id, receiver.id, "50.00"), teller)

    db.refresh(sender)
    db.refresh(receiver)
    assert sender.balance == Decimal("30.00")
    assert receiver.balance == Decimal("0.00")
    assert service.list_account_transactions(receiver.id) == []


def test_transfer_to_frozen_account_is_rejected_and_sender_keeps_money(
    db: Session,
) -> None:
    sender, receiver, teller = setup_pair(db)
    fund_account(db, sender, "100.00")
    AccountService(db).set_status(receiver.id, AccountStatus.FROZEN)

    with pytest.raises(AppError):
        TransactionService(db).transfer(
            transfer_data(sender.id, receiver.id, "10.00"), teller
        )

    db.refresh(sender)
    assert sender.balance == Decimal("100.00")


def test_transfer_to_missing_account_is_rejected(db: Session) -> None:
    sender, _, teller = setup_pair(db)
    fund_account(db, sender, "100.00")

    with pytest.raises(NotFoundError):
        TransactionService(db).transfer(
            transfer_data(sender.id, uuid.uuid4(), "10.00"), teller
        )

    db.refresh(sender)
    assert sender.balance == Decimal("100.00")


def test_opposite_transfers_both_succeed(db: Session) -> None:
    sender, receiver, teller = setup_pair(db)
    fund_account(db, sender, "100.00")
    fund_account(db, receiver, "100.00")
    service = TransactionService(db)

    service.transfer(transfer_data(sender.id, receiver.id, "30.00"), teller)
    service.transfer(transfer_data(receiver.id, sender.id, "10.00"), teller)

    assert sender.balance == Decimal("80.00")
    assert receiver.balance == Decimal("120.00")


def test_money_is_conserved_across_transfers(db: Session) -> None:
    sender, receiver, teller = setup_pair(db)
    fund_account(db, sender, "100.00")
    service = TransactionService(db)

    service.transfer(transfer_data(sender.id, receiver.id, "33.33"), teller)
    service.transfer(transfer_data(receiver.id, sender.id, "11.11"), teller)

    assert sender.balance + receiver.balance == Decimal("100.00")
    ledger = LedgerService(db)
    assert ledger.ledger_balance(sender.id) == sender.balance
    assert ledger.ledger_balance(receiver.id) == receiver.balance


def test_transfer_to_same_account_is_rejected_by_schema() -> None:
    account_id = uuid.uuid4()

    with pytest.raises(ValidationError):
        transfer_data(account_id, account_id, "10.00")
