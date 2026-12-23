from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.enums import Role
from tests.factories import auth_headers, create_customer, create_user

URL = "/api/v1/customers"


def test_teller_can_search_by_national_id(client: TestClient, db: Session) -> None:
    teller = create_user(db, Role.TELLER)
    create_customer(db, national_id="ET7000001")
    create_customer(db, national_id="ET8000002")

    response = client.get(URL, params={"q": "et7000"}, headers=auth_headers(teller))

    assert response.status_code == 200
    assert [c["national_id"] for c in response.json()] == ["ET7000001"]


def test_customer_cannot_search(client: TestClient, db: Session) -> None:
    user = create_user(db, Role.CUSTOMER)

    response = client.get(URL, params={"q": "abe"}, headers=auth_headers(user))

    assert response.status_code == 403


def test_search_text_is_limited_to_100_characters(
    client: TestClient, db: Session
) -> None:
    teller = create_user(db, Role.TELLER)

    response = client.get(URL, params={"q": "a" * 101}, headers=auth_headers(teller))

    assert response.status_code == 422
