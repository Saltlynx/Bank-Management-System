from datetime import date

from sqlalchemy.orm import Session

from app.modules.customers.schemas import CustomerCreate
from app.modules.customers.service import CustomerService


def add(db: Session, first: str, last: str, national_id: str) -> None:
    CustomerService(db).create_customer(
        CustomerCreate(
            first_name=first,
            last_name=last,
            date_of_birth=date(1990, 5, 17),
            national_id=national_id,
            phone="+251911223344",
            address="Bole, Addis Ababa",
        )
    )


def seed(db: Session) -> None:
    add(db, "Abebe", "Kebede", "ET1000001")
    add(db, "Hana", "Tesfaye", "ET2000002")
    add(db, "Abel", "Girma", "ET3000003")


def found(db: Session, search: str) -> list[str]:
    customers = CustomerService(db).list_customers(search=search)
    return sorted(c.first_name for c in customers)


def test_search_matches_part_of_a_name_ignoring_case(db: Session) -> None:
    seed(db)

    assert found(db, "abe") == ["Abebe", "Abel"]


def test_search_matches_a_full_name(db: Session) -> None:
    seed(db)

    assert found(db, "hana tesfaye") == ["Hana"]


def test_search_matches_national_id_ignoring_case(db: Session) -> None:
    seed(db)

    assert found(db, "et2000") == ["Hana"]


def test_search_with_no_match_returns_nothing(db: Session) -> None:
    seed(db)

    assert found(db, "zzz") == []


def test_wildcard_characters_are_plain_text(db: Session) -> None:
    seed(db)

    assert found(db, "%") == []
    assert found(db, "_") == []


def test_blank_search_returns_everyone(db: Session) -> None:
    seed(db)

    assert len(found(db, "   ")) == 3


def test_search_respects_the_limit(db: Session) -> None:
    seed(db)

    result = CustomerService(db).list_customers(limit=1, search="abe")

    assert len(result) == 1
