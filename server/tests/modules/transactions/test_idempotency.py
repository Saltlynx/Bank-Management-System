import uuid
from decimal import Decimal

import pytest
from sqlalchemy.orm import Session

from app.core.enums import Role
from app.core.exceptions import ConflictError
from app.modules.transactions.idempotency import hash_request
from app.modules.transactions.schemas import CashOperation
from app.modules.transactions.service import TransactionService
from tests.factories import create_account, create_customer, create_user


def op(account_id: uuid.UUID, amount: str) -> CashOperation:
    return CashOperation(account_id=account_id, amount=Decimal(amount))


def test_hash_ignores_amount_formatting() -> None:
    account_id = uuid.uuid4()

    assert hash_request("deposit", op(account_id, "10")) == hash_request(
        "deposit", op(account_id, "10.00")
    )


def test_hash_differs_by_kind_and_amount() -> None:
    account_id = uuid.uuid4()
    base = hash_request("deposit", op(account_id, "10.00"))

    assert base != hash_request("withdrawal", op(account_id, "10.00"))
    assert base != hash_request("deposit", op(account_id, "11.00"))


def test_replay_returns_the_same_transaction(db: Session) -> None:
    account = create_account(db, create_customer(db).id)
    teller = create_user(db, Role.TELLER)
    service = TransactionService(db)

    first = service.deposit(op(account.id, "25.00"), teller, "retry-key-001")
    second = service.deposit(op(account.id, "25.00"), teller, "retry-key-001")

    assert first.id == second.id
    assert account.balance == Decimal("25.00")


def test_reused_key_with_different_data_is_a_conflict(db: Session) -> None:
    account = create_account(db, create_customer(db).id)
    teller = create_user(db, Role.TELLER)
    service = TransactionService(db)
    service.deposit(op(account.id, "25.00"), teller, "retry-key-001")

    with pytest.raises(ConflictError):
        service.deposit(op(account.id, "26.00"), teller, "retry-key-001")


def test_two_users_can_use_the_same_key_text(db: Session) -> None:
    account = create_account(db, create_customer(db).id)
    teller = create_user(db, Role.TELLER)
    manager = create_user(db, Role.MANAGER)
    service = TransactionService(db)

    first = service.deposit(op(account.id, "10.00"), teller, "shared-key-01")
    second = service.deposit(op(account.id, "10.00"), manager, "shared-key-01")

    assert first.id != second.id
    assert account.balance == Decimal("20.00")
