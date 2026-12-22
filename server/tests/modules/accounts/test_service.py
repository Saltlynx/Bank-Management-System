import uuid
from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.enums import AccountStatus, AccountType, KYCStatus
from app.core.exceptions import AppError, NotFoundError
from app.modules.accounts.models import Account
from app.modules.accounts.schemas import AccountCreate
from app.modules.accounts.service import AccountService
from app.utils.account_number import is_valid_account_number
from tests.factories import create_customer


def open_account(
    db: Session,
    customer_id: uuid.UUID,
    account_type: AccountType = AccountType.SAVINGS,
) -> Account:
    data = AccountCreate(customer_id=customer_id, account_type=account_type)
    return AccountService(db).open_account(data)


def test_new_account_is_active_with_zero_balance(db: Session) -> None:
    customer = create_customer(db)

    account = open_account(db, customer.id)

    assert account.status == AccountStatus.ACTIVE
    assert account.account_type == AccountType.SAVINGS
    assert account.balance == Decimal("0.00")
    assert is_valid_account_number(account.account_number)


def test_unverified_customer_cannot_open_account(db: Session) -> None:
    customer = create_customer(db, kyc_status=KYCStatus.PENDING)

    with pytest.raises(AppError):
        open_account(db, customer.id)


def test_missing_customer_is_rejected(db: Session) -> None:
    with pytest.raises(NotFoundError):
        open_account(db, uuid.uuid4())


def test_customer_can_have_several_accounts_with_unique_numbers(db: Session) -> None:
    customer = create_customer(db)

    first = open_account(db, customer.id)
    second = open_account(db, customer.id, AccountType.CHECKING)

    assert first.account_number != second.account_number


def test_get_missing_account_raises(db: Session) -> None:
    with pytest.raises(NotFoundError):
        AccountService(db).get_account(uuid.uuid4())


def test_get_account_by_number(db: Session) -> None:
    customer = create_customer(db)
    account = open_account(db, customer.id)

    found = AccountService(db).get_account_by_number(account.account_number)

    assert found.id == account.id


def test_list_customer_accounts_returns_only_that_customers(db: Session) -> None:
    ana = create_customer(db, national_id="ET1111111")
    ben = create_customer(db, national_id="ET2222222")
    open_account(db, ana.id)
    open_account(db, ana.id, AccountType.CHECKING)
    open_account(db, ben.id)

    accounts = AccountService(db).list_customer_accounts(ana.id)

    assert len(accounts) == 2
    assert {account.customer_id for account in accounts} == {ana.id}


def test_account_can_be_frozen_and_unfrozen(db: Session) -> None:
    customer = create_customer(db)
    account = open_account(db, customer.id)
    service = AccountService(db)

    frozen = service.set_status(account.id, AccountStatus.FROZEN)
    assert frozen.status == AccountStatus.FROZEN

    active = service.set_status(account.id, AccountStatus.ACTIVE)
    assert active.status == AccountStatus.ACTIVE


def test_account_with_zero_balance_can_be_closed(db: Session) -> None:
    customer = create_customer(db)
    account = open_account(db, customer.id)

    closed = AccountService(db).set_status(account.id, AccountStatus.CLOSED)

    assert closed.status == AccountStatus.CLOSED


def test_account_with_money_cannot_be_closed(db: Session) -> None:
    customer = create_customer(db)
    account = open_account(db, customer.id)
    account.balance = Decimal("10.00")
    db.flush()

    with pytest.raises(AppError):
        AccountService(db).set_status(account.id, AccountStatus.CLOSED)


def test_closed_account_cannot_be_reopened(db: Session) -> None:
    customer = create_customer(db)
    account = open_account(db, customer.id)
    service = AccountService(db)
    service.set_status(account.id, AccountStatus.CLOSED)

    with pytest.raises(AppError):
        service.set_status(account.id, AccountStatus.ACTIVE)


def test_database_rejects_negative_balance(db: Session) -> None:
    customer = create_customer(db)
    account = open_account(db, customer.id)
    account.balance = Decimal("-1.00")

    with pytest.raises(IntegrityError):
        db.flush()
