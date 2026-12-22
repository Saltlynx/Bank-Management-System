import uuid
from decimal import Decimal

import pytest
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.enums import AccountStatus, EntryType, SystemAccount
from app.core.exceptions import AppError, InsufficientFundsError, NotFoundError
from app.modules.accounts.service import AccountService
from app.modules.ledger.schemas import PostingLine
from app.modules.ledger.service import LedgerService
from tests.factories import create_account, create_customer, fund_account


def credit(account_id: uuid.UUID, amount: str) -> PostingLine:
    return PostingLine(
        account_id=account_id, entry_type=EntryType.CREDIT, amount=Decimal(amount)
    )


def debit(account_id: uuid.UUID, amount: str) -> PostingLine:
    return PostingLine(
        account_id=account_id, entry_type=EntryType.DEBIT, amount=Decimal(amount)
    )


def cash(entry_type: EntryType, amount: str) -> PostingLine:
    return PostingLine(
        system_account=SystemAccount.CASH,
        entry_type=entry_type,
        amount=Decimal(amount),
    )


def test_deposit_credits_the_account_and_records_both_sides(db: Session) -> None:
    account = create_account(db, create_customer(db).id)

    journal_id = LedgerService(db).post(
        [cash(EntryType.DEBIT, "100.00"), credit(account.id, "100.00")], "Deposit"
    )

    assert account.balance == Decimal("100.00")
    entries = LedgerService(db).list_journal(journal_id)
    assert len(entries) == 2
    assert {entry.entry_type for entry in entries} == {
        EntryType.DEBIT,
        EntryType.CREDIT,
    }
    customer_line = next(e for e in entries if e.account_id == account.id)
    assert customer_line.balance_after == Decimal("100.00")
    assert customer_line.description == "Deposit"


def test_withdrawal_debits_the_account(db: Session) -> None:
    account = create_account(db, create_customer(db).id)
    fund_account(db, account, "100.00")

    LedgerService(db).post(
        [debit(account.id, "30.00"), cash(EntryType.CREDIT, "30.00")], "Withdrawal"
    )

    assert account.balance == Decimal("70.00")


def test_transfer_moves_money_between_accounts(db: Session) -> None:
    sender = create_account(db, create_customer(db, national_id="ET1111111").id)
    receiver = create_account(db, create_customer(db, national_id="ET2222222").id)
    fund_account(db, sender, "100.00")

    journal_id = LedgerService(db).post(
        [debit(sender.id, "40.00"), credit(receiver.id, "40.00")], "Transfer"
    )

    assert sender.balance == Decimal("60.00")
    assert receiver.balance == Decimal("40.00")
    entries = LedgerService(db).list_journal(journal_id)
    assert {entry.journal_id for entry in entries} == {journal_id}


def test_insufficient_funds_is_rejected_and_nothing_changes(db: Session) -> None:
    account = create_account(db, create_customer(db).id)
    fund_account(db, account, "50.00")

    with pytest.raises(InsufficientFundsError):
        LedgerService(db).post(
            [debit(account.id, "80.00"), cash(EntryType.CREDIT, "80.00")]
        )
    db.rollback()  # what the request handling does when an error happens

    db.refresh(account)
    assert account.balance == Decimal("50.00")
    assert len(LedgerService(db).list_account_entries(account.id)) == 1


def test_unbalanced_journal_is_rejected(db: Session) -> None:
    account = create_account(db, create_customer(db).id)

    with pytest.raises(AppError):
        LedgerService(db).post(
            [cash(EntryType.DEBIT, "100.00"), credit(account.id, "90.00")]
        )


def test_single_line_journal_is_rejected(db: Session) -> None:
    account = create_account(db, create_customer(db).id)

    with pytest.raises(AppError):
        LedgerService(db).post([credit(account.id, "10.00")])


def test_frozen_account_cannot_take_part(db: Session) -> None:
    account = create_account(db, create_customer(db).id)
    AccountService(db).set_status(account.id, AccountStatus.FROZEN)

    with pytest.raises(AppError):
        LedgerService(db).post(
            [cash(EntryType.DEBIT, "10.00"), credit(account.id, "10.00")]
        )


def test_missing_account_is_rejected(db: Session) -> None:
    with pytest.raises(NotFoundError):
        LedgerService(db).post(
            [cash(EntryType.DEBIT, "10.00"), credit(uuid.uuid4(), "10.00")]
        )


def test_ledger_balance_always_matches_account_balance(db: Session) -> None:
    sender = create_account(db, create_customer(db, national_id="ET1111111").id)
    receiver = create_account(db, create_customer(db, national_id="ET2222222").id)
    service = LedgerService(db)

    fund_account(db, sender, "500.00")
    service.post([debit(sender.id, "125.50"), credit(receiver.id, "125.50")])
    service.post([debit(receiver.id, "25.25"), cash(EntryType.CREDIT, "25.25")])
    db.commit()
    db.refresh(sender)
    db.refresh(receiver)

    assert service.ledger_balance(sender.id) == sender.balance == Decimal("374.50")
    assert service.ledger_balance(receiver.id) == receiver.balance == Decimal("100.25")


def test_list_account_entries_returns_only_that_account(db: Session) -> None:
    first = create_account(db, create_customer(db, national_id="ET1111111").id)
    second = create_account(db, create_customer(db, national_id="ET2222222").id)
    fund_account(db, first, "10.00")
    fund_account(db, second, "20.00")

    entries = LedgerService(db).list_account_entries(first.id)

    assert len(entries) == 1
    assert entries[0].account_id == first.id


def test_line_with_both_targets_is_rejected() -> None:
    with pytest.raises(ValidationError):
        PostingLine(
            account_id=uuid.uuid4(),
            system_account=SystemAccount.CASH,
            entry_type=EntryType.DEBIT,
            amount=Decimal("1.00"),
        )


def test_line_with_no_target_is_rejected() -> None:
    with pytest.raises(ValidationError):
        PostingLine(entry_type=EntryType.DEBIT, amount=Decimal("1.00"))


def test_zero_amount_is_rejected() -> None:
    with pytest.raises(ValidationError):
        cash(EntryType.DEBIT, "0.00")


def test_more_than_two_decimal_places_is_rejected() -> None:
    with pytest.raises(ValidationError):
        cash(EntryType.DEBIT, "1.005")
