import uuid
from decimal import Decimal

import pytest
from sqlalchemy.orm import Session

from app.core.enums import NotificationType, Role
from app.core.exceptions import InsufficientFundsError
from app.modules.accounts.models import Account
from app.modules.notifications.service import NotificationService
from app.modules.notifications.stream import hub
from app.modules.transactions.schemas import CashOperation, TransferCreate
from app.modules.transactions.service import TransactionService
from app.modules.users.models import User
from tests.factories import create_account, create_customer, create_user, fund_account


def owner_with_account(
    db: Session, national_id: str, email: str
) -> tuple[User, Account]:
    user = create_user(db, Role.CUSTOMER, email=email)
    customer = create_customer(db, national_id=national_id, user_id=user.id)
    return user, create_account(db, customer.id)


def inbox(db: Session, user: User):
    return NotificationService(db).list_notifications(user.id)


def cash(account: Account, amount: str) -> CashOperation:
    return CashOperation(account_id=account.id, amount=Decimal(amount))


def test_deposit_tells_the_owner_with_a_masked_number(db: Session) -> None:
    owner, account = owner_with_account(db, "ET1111111", "owner.test@bank.com")
    teller = create_user(db, Role.TELLER)

    TransactionService(db).deposit(cash(account, "1250.50"), teller)

    messages = inbox(db, owner)
    assert len(messages) == 1
    message = messages[0]
    assert message.type == NotificationType.MONEY_IN.value
    assert "1,250.50 ETB" in message.body
    assert f"****{account.account_number[-4:]}" in message.body
    assert account.account_number not in message.body
    assert "New balance: 1,250.50 ETB" in message.body


def test_withdrawal_tells_the_owner(db: Session) -> None:
    owner, account = owner_with_account(db, "ET1111111", "owner.test@bank.com")
    teller = create_user(db, Role.TELLER)
    fund_account(db, account, "500.00")

    TransactionService(db).withdraw(cash(account, "120.00"), teller)

    message = inbox(db, owner)[0]
    assert message.type == NotificationType.MONEY_OUT.value
    assert "120.00 ETB" in message.body
    assert "New balance: 380.00 ETB" in message.body


def test_transfer_tells_both_sides_and_not_the_teller(db: Session) -> None:
    sender, sender_account = owner_with_account(db, "ET1111111", "sender.test@bank.com")
    receiver, receiver_account = owner_with_account(
        db, "ET2222222", "receiver.test@bank.com"
    )
    teller = create_user(db, Role.TELLER)
    fund_account(db, sender_account, "100.00")

    TransactionService(db).transfer(
        TransferCreate(
            source_account_id=sender_account.id,
            destination_account_id=receiver_account.id,
            amount=Decimal("40.00"),
        ),
        teller,
    )

    sent = inbox(db, sender)[0]
    received = inbox(db, receiver)[0]
    assert sent.type == NotificationType.MONEY_OUT.value
    assert received.type == NotificationType.MONEY_IN.value
    assert "New balance: 60.00 ETB" in sent.body
    assert "New balance: 40.00 ETB" in received.body
    assert receiver_account.account_number not in sent.body
    assert sender_account.account_number not in received.body
    assert inbox(db, teller) == []


def test_walk_in_customers_without_a_login_are_skipped(db: Session) -> None:
    account = create_account(db, create_customer(db).id)
    teller = create_user(db, Role.TELLER)

    TransactionService(db).deposit(cash(account, "10.00"), teller)

    assert account.balance == Decimal("10.00")
    assert inbox(db, teller) == []


def test_a_failed_withdrawal_sends_nothing(db: Session) -> None:
    owner, account = owner_with_account(db, "ET1111111", "owner.test@bank.com")
    teller = create_user(db, Role.TELLER)

    with pytest.raises(InsufficientFundsError):
        TransactionService(db).withdraw(cash(account, "5.00"), teller)

    assert inbox(db, owner) == []


def test_the_owner_is_pushed_live_only_after_the_commit(
    db: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    owner, account = owner_with_account(db, "ET1111111", "owner.test@bank.com")
    teller = create_user(db, Role.TELLER)
    pushed: list[uuid.UUID] = []
    monkeypatch.setattr(hub, "publish", lambda user_id, _msg: pushed.append(user_id))

    TransactionService(db).deposit(cash(account, "10.00"), teller)

    assert pushed == [owner.id]
