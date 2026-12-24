import pytest
from sqlalchemy.orm import Session

from app.core.enums import KYCStatus, NotificationType, Role
from app.core.exceptions import AppError, ConflictError
from app.modules.customers.models import Customer
from app.modules.customers.service import CustomerService
from app.modules.notifications.models import Notification
from app.modules.notifications.service import NotificationService
from app.modules.users.models import User
from tests.factories import create_customer, create_user


def pending(db: Session) -> Customer:
    return create_customer(db, kyc_status=KYCStatus.PENDING)


def inbox(db: Session, user: User) -> list[Notification]:
    return NotificationService(db).list_notifications(user.id)


def test_submit_moves_the_customer_to_submitted(db: Session) -> None:
    teller = create_user(db, Role.TELLER)
    customer = pending(db)

    result = CustomerService(db).submit_for_verification(customer.id, teller)

    assert result.kyc_status == KYCStatus.SUBMITTED
    assert result.kyc_submitted_by == teller.id


def test_every_manager_is_notified_but_not_the_teller(db: Session) -> None:
    teller = create_user(db, Role.TELLER)
    first = create_user(db, Role.MANAGER)
    second = create_user(db, Role.MANAGER, email="manager2.test@bank.com")
    customer = pending(db)

    CustomerService(db).submit_for_verification(customer.id, teller)

    for manager in (first, second):
        messages = inbox(db, manager)
        assert len(messages) == 1
        assert messages[0].type == NotificationType.KYC_SUBMITTED.value
        assert messages[0].data["link"] == f"/customers/{customer.id}"
        assert "Abebe Kebede" in messages[0].body
    assert inbox(db, teller) == []


def test_other_tellers_are_not_notified(db: Session) -> None:
    teller = create_user(db, Role.TELLER)
    colleague = create_user(db, Role.TELLER, email="teller2.test@bank.com")
    create_user(db, Role.MANAGER)

    CustomerService(db).submit_for_verification(pending(db).id, teller)

    assert inbox(db, colleague) == []


def test_a_submitted_customer_cannot_be_submitted_again(db: Session) -> None:
    teller = create_user(db, Role.TELLER)
    customer = pending(db)
    service = CustomerService(db)
    service.submit_for_verification(customer.id, teller)

    with pytest.raises(ConflictError):
        service.submit_for_verification(customer.id, teller)


def test_a_verified_customer_cannot_be_submitted(db: Session) -> None:
    teller = create_user(db, Role.TELLER)
    customer = create_customer(db, kyc_status=KYCStatus.VERIFIED)

    with pytest.raises(AppError):
        CustomerService(db).submit_for_verification(customer.id, teller)


def test_approval_notifies_the_teller_who_submitted(db: Session) -> None:
    teller = create_user(db, Role.TELLER)
    manager = create_user(db, Role.MANAGER)
    customer = pending(db)
    service = CustomerService(db)
    service.submit_for_verification(customer.id, teller)

    result = service.set_kyc_status(
        customer.id, KYCStatus.VERIFIED, acting_user=manager
    )

    assert result.kyc_status == KYCStatus.VERIFIED
    assert result.kyc_reviewed_by == manager.id
    messages = inbox(db, teller)
    assert [m.type for m in messages] == [NotificationType.KYC_APPROVED.value]
    assert inbox(db, manager)[0].type == NotificationType.KYC_SUBMITTED.value


def test_rejection_carries_the_note_and_the_teller_can_resubmit(db: Session) -> None:
    teller = create_user(db, Role.TELLER)
    manager = create_user(db, Role.MANAGER)
    customer = pending(db)
    service = CustomerService(db)
    service.submit_for_verification(customer.id, teller)

    rejected = service.set_kyc_status(
        customer.id, KYCStatus.REJECTED, acting_user=manager, note="ID photo is blurry"
    )

    assert rejected.kyc_note == "ID photo is blurry"
    message = inbox(db, teller)[0]
    assert message.type == NotificationType.KYC_REJECTED.value
    assert "ID photo is blurry" in message.body

    again = service.submit_for_verification(customer.id, teller)
    assert again.kyc_status == KYCStatus.SUBMITTED
    assert again.kyc_note is None


def test_a_manager_can_verify_directly_without_a_submission(db: Session) -> None:
    manager = create_user(db, Role.MANAGER)
    customer = pending(db)

    result = CustomerService(db).set_kyc_status(
        customer.id, KYCStatus.VERIFIED, acting_user=manager
    )

    assert result.kyc_status == KYCStatus.VERIFIED
    assert inbox(db, manager) == []


def test_a_reviewer_who_also_submitted_gets_no_message_about_it(db: Session) -> None:
    manager = create_user(db, Role.MANAGER)
    customer = pending(db)
    service = CustomerService(db)
    service.submit_for_verification(customer.id, manager)

    service.set_kyc_status(customer.id, KYCStatus.VERIFIED, acting_user=manager)

    assert inbox(db, manager) == []


def test_submitted_cannot_be_set_through_the_review_method(db: Session) -> None:
    manager = create_user(db, Role.MANAGER)

    with pytest.raises(AppError):
        CustomerService(db).set_kyc_status(
            pending(db).id, KYCStatus.SUBMITTED, acting_user=manager
        )


def test_list_can_be_filtered_by_status(db: Session) -> None:
    teller = create_user(db, Role.TELLER)
    waiting = create_customer(db, national_id="ET1111111", kyc_status=KYCStatus.PENDING)
    create_customer(db, national_id="ET2222222", kyc_status=KYCStatus.PENDING)
    service = CustomerService(db)
    service.submit_for_verification(waiting.id, teller)

    result = service.list_customers(kyc_status=KYCStatus.SUBMITTED)

    assert [c.id for c in result] == [waiting.id]
