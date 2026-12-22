import uuid
from decimal import Decimal

import pytest
from sqlalchemy.orm import Session

from app.core.enums import AccountStatus, AuditAction, KYCStatus, Role
from app.core.exceptions import InsufficientFundsError
from app.modules.accounts.service import AccountService
from app.modules.audit.service import AuditService
from app.modules.customers.service import CustomerService
from app.modules.transactions.schemas import CashOperation, TransferCreate
from app.modules.transactions.service import TransactionService
from tests.factories import create_account, create_customer, create_user, fund_account


def test_record_adds_a_row_with_details(db: Session) -> None:
    user = create_user(db, Role.ADMIN)
    entity_id = uuid.uuid4()

    AuditService(db).record(
        AuditAction.USER_UPDATED,
        user_id=user.id,
        entity_type="user",
        entity_id=entity_id,
        details={"note": "hello"},
    )

    logs = AuditService(db).list_logs(entity_id=entity_id)
    assert len(logs) == 1
    assert logs[0].action == "user.updated"
    assert logs[0].details == {"note": "hello"}
    assert logs[0].user_id == user.id


def test_deposit_writes_an_audit_row_with_the_amount(db: Session) -> None:
    account = create_account(db, create_customer(db).id)
    teller = create_user(db, Role.TELLER)

    transaction = TransactionService(db).deposit(
        CashOperation(account_id=account.id, amount=Decimal("100.00")), teller
    )

    logs = AuditService(db).list_logs(user_id=teller.id)
    assert len(logs) == 1
    assert logs[0].action == "transaction.deposit"
    assert logs[0].entity_id == transaction.id
    assert logs[0].details["amount"] == "100.00"
    assert logs[0].details["destination_account_id"] == str(account.id)


def test_transfer_writes_an_audit_row(db: Session) -> None:
    sender = create_account(db, create_customer(db, "ET1111111").id)
    receiver = create_account(db, create_customer(db, "ET2222222").id)
    teller = create_user(db, Role.TELLER)
    fund_account(db, sender, "100.00")

    TransactionService(db).transfer(
        TransferCreate(
            source_account_id=sender.id,
            destination_account_id=receiver.id,
            amount=Decimal("40.00"),
        ),
        teller,
    )

    logs = AuditService(db).list_logs(user_id=teller.id)
    assert [log.action for log in logs] == ["transaction.transfer"]


def test_failed_withdrawal_leaves_no_audit_row(db: Session) -> None:
    account = create_account(db, create_customer(db).id)
    teller = create_user(db, Role.TELLER)

    with pytest.raises(InsufficientFundsError):
        TransactionService(db).withdraw(
            CashOperation(account_id=account.id, amount=Decimal("5.00")), teller
        )

    assert AuditService(db).list_logs(user_id=teller.id) == []


def test_kyc_change_records_old_and_new_status(db: Session) -> None:
    manager = create_user(db, Role.MANAGER)
    customer = create_customer(db, kyc_status=KYCStatus.PENDING)

    CustomerService(db).set_kyc_status(
        customer.id, KYCStatus.VERIFIED, acting_user=manager
    )

    logs = AuditService(db).list_logs(user_id=manager.id)
    assert logs[0].action == "customer.kyc_changed"
    assert logs[0].details == {"from": "pending", "to": "verified"}


def test_account_status_change_is_audited(db: Session) -> None:
    manager = create_user(db, Role.MANAGER)
    account = create_account(db, create_customer(db).id)

    AccountService(db).set_status(account.id, AccountStatus.FROZEN, acting_user=manager)

    logs = AuditService(db).list_logs(entity_id=account.id)
    assert logs[0].action == "account.status_changed"
    assert logs[0].details == {"from": "active", "to": "frozen"}
    assert logs[0].user_id == manager.id
