from datetime import date

import pytest
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.modules.customers.schemas import CustomerCreate, CustomerUpdate
from app.modules.customers.service import CustomerService
from app.utils.validators import normalize_phone, phone_search_digits


@pytest.mark.parametrize(
    "written",
    [
        "0911223344",
        "911223344",
        "+251911223344",
        "251911223344",
        "00251911223344",
        "+251 911 223 344",
        "0911-223-344",
        "(0911) 223344",
    ],
)
def test_every_common_way_of_writing_a_number_is_normalized(written: str) -> None:
    assert normalize_phone(written) == "+251911223344"


def test_the_07_prefix_is_accepted() -> None:
    assert normalize_phone("0711223344") == "+251711223344"


@pytest.mark.parametrize(
    "written", ["", "abc", "0111223344", "091122334", "09112233445", "+44 7911 123456"]
)
def test_other_numbers_are_rejected(written: str) -> None:
    assert normalize_phone(written) is None


def test_search_digits_ignore_prefix_and_formatting() -> None:
    assert phone_search_digits("0911223344") == "911223344"
    assert phone_search_digits("+251 911 223 344") == "911223344"
    assert phone_search_digits("0911") == "911"


def test_text_that_is_not_a_phone_is_not_a_phone_search() -> None:
    assert phone_search_digits("abebe") is None
    assert phone_search_digits("ET1234567") is None
    assert phone_search_digits("09") is None


def test_schema_stores_the_normalized_number() -> None:
    data = CustomerCreate(
        first_name="Abebe",
        last_name="Kebede",
        date_of_birth=date(1990, 5, 17),
        national_id="ET1234567",
        phone="0911 223 344",
        address="Bole, Addis Ababa",
    )

    assert data.phone == "+251911223344"


def test_schema_rejects_a_foreign_or_malformed_number() -> None:
    with pytest.raises(ValidationError):
        CustomerUpdate(phone="12345")


def add(db: Session, first: str, national_id: str, phone: str) -> None:
    CustomerService(db).create_customer(
        CustomerCreate(
            first_name=first,
            last_name="Tester",
            date_of_birth=date(1990, 5, 17),
            national_id=national_id,
            phone=phone,
            address="Bole, Addis Ababa",
        )
    )


@pytest.mark.parametrize(
    "search", ["0911223344", "911223344", "+251911223344", "251911223344", "0911"]
)
def test_all_phone_spellings_find_the_same_customer(db: Session, search: str) -> None:
    add(db, "Abebe", "ET1111111", "+251911223344")
    add(db, "Hana", "ET2222222", "0922334455")

    found = CustomerService(db).list_customers(search=search)

    assert [c.first_name for c in found] == ["Abebe"]


def test_customers_sharing_a_phone_are_all_returned(db: Session) -> None:
    add(db, "Abebe", "ET1111111", "0911223344")
    add(db, "Almaz", "ET2222222", "0911223344")

    found = CustomerService(db).list_customers(search="0911223344")

    assert sorted(c.first_name for c in found) == ["Abebe", "Almaz"]
