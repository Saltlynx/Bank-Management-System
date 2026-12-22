import uuid
from datetime import date, timedelta

import pytest
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.enums import KYCStatus, Role
from app.core.exceptions import AppError, ConflictError, NotFoundError
from app.modules.customers.schemas import CustomerCreate, CustomerUpdate
from app.modules.customers.service import CustomerService
from tests.factories import create_user


def make_data(**overrides: object) -> CustomerCreate:
    values: dict[str, object] = {
        "first_name": "Abebe",
        "last_name": "Kebede",
        "date_of_birth": date(1990, 5, 17),
        "national_id": "ET1234567",
        "phone": "+251911223344",
        "address": "Bole, Addis Ababa",
    }
    values.update(overrides)
    return CustomerCreate(**values)  # type: ignore[arg-type]


def test_new_customer_starts_with_pending_kyc(db: Session) -> None:
    customer = CustomerService(db).create_customer(make_data())

    assert customer.id is not None
    assert customer.kyc_status == KYCStatus.PENDING
    assert customer.user_id is None


def test_national_id_is_normalized(db: Session) -> None:
    customer = CustomerService(db).create_customer(
        make_data(national_id="  et1234567 ")
    )

    assert customer.national_id == "ET1234567"


def test_duplicate_national_id_is_rejected(db: Session) -> None:
    service = CustomerService(db)
    service.create_customer(make_data())

    with pytest.raises(ConflictError):
        service.create_customer(make_data(national_id="et1234567"))


def test_customer_can_be_linked_to_a_customer_user(db: Session) -> None:
    user = create_user(db, Role.CUSTOMER)

    customer = CustomerService(db).create_customer(make_data(user_id=user.id))

    assert customer.user_id == user.id


def test_staff_user_cannot_be_linked(db: Session) -> None:
    teller = create_user(db, Role.TELLER)

    with pytest.raises(AppError):
        CustomerService(db).create_customer(make_data(user_id=teller.id))


def test_linking_a_missing_user_is_rejected(db: Session) -> None:
    with pytest.raises(NotFoundError):
        CustomerService(db).create_customer(make_data(user_id=uuid.uuid4()))


def test_user_cannot_be_linked_twice(db: Session) -> None:
    user = create_user(db, Role.CUSTOMER)
    service = CustomerService(db)
    service.create_customer(make_data(user_id=user.id))

    with pytest.raises(ConflictError):
        service.create_customer(make_data(user_id=user.id, national_id="ET7654321"))


def test_under_18_is_rejected_by_schema() -> None:
    ten_years_ago = date.today() - timedelta(days=365 * 10)

    with pytest.raises(ValidationError):
        make_data(date_of_birth=ten_years_ago)


def test_invalid_phone_is_rejected_by_schema() -> None:
    with pytest.raises(ValidationError):
        make_data(phone="not-a-phone")


def test_get_missing_customer_raises(db: Session) -> None:
    with pytest.raises(NotFoundError):
        CustomerService(db).get_customer(uuid.uuid4())


def test_update_changes_only_the_given_fields(db: Session) -> None:
    service = CustomerService(db)
    customer = service.create_customer(make_data())

    updated = service.update_customer(
        customer.id, CustomerUpdate(phone="+251922334455")
    )

    assert updated.phone == "+251922334455"
    assert updated.first_name == "Abebe"
    assert updated.national_id == "ET1234567"


def test_set_kyc_status(db: Session) -> None:
    service = CustomerService(db)
    customer = service.create_customer(make_data())

    verified = service.set_kyc_status(customer.id, KYCStatus.VERIFIED)

    assert verified.kyc_status == KYCStatus.VERIFIED


def test_list_customers_respects_limit(db: Session) -> None:
    service = CustomerService(db)
    service.create_customer(make_data(national_id="ET1111111"))
    service.create_customer(make_data(national_id="ET2222222"))

    assert len(service.list_customers(limit=1)) == 1
