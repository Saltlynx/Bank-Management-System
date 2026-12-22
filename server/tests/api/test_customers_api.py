import uuid
from datetime import date

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.enums import Role
from app.modules.customers.schemas import CustomerCreate
from app.modules.customers.service import CustomerService
from tests.factories import auth_headers, create_user

URL = "/api/v1/customers"

NEW_CUSTOMER = {
    "first_name": "Abebe",
    "last_name": "Kebede",
    "date_of_birth": "1990-05-17",
    "national_id": "ET1234567",
    "phone": "+251911223344",
    "address": "Bole, Addis Ababa",
}


def make_customer(db: Session, **overrides: object):
    values: dict[str, object] = {
        "first_name": "Abebe",
        "last_name": "Kebede",
        "date_of_birth": date(1990, 5, 17),
        "national_id": "ET1234567",
        "phone": "+251911223344",
        "address": "Bole, Addis Ababa",
    }
    values.update(overrides)
    return CustomerService(db).create_customer(CustomerCreate(**values))  # type: ignore[arg-type]


def test_teller_can_create_customer(client: TestClient, db: Session) -> None:
    teller = create_user(db, Role.TELLER)

    response = client.post(URL, json=NEW_CUSTOMER, headers=auth_headers(teller))

    assert response.status_code == 201
    body = response.json()
    assert body["national_id"] == "ET1234567"
    assert body["kyc_status"] == "pending"


def test_customer_cannot_create_customer(client: TestClient, db: Session) -> None:
    user = create_user(db, Role.CUSTOMER)

    response = client.post(URL, json=NEW_CUSTOMER, headers=auth_headers(user))

    assert response.status_code == 403


def test_create_customer_without_token_is_rejected(client: TestClient) -> None:
    assert client.post(URL, json=NEW_CUSTOMER).status_code == 401


def test_duplicate_national_id_returns_409(client: TestClient, db: Session) -> None:
    teller = create_user(db, Role.TELLER)
    headers = auth_headers(teller)
    client.post(URL, json=NEW_CUSTOMER, headers=headers)

    response = client.post(URL, json=NEW_CUSTOMER, headers=headers)

    assert response.status_code == 409


def test_invalid_phone_returns_422(client: TestClient, db: Session) -> None:
    teller = create_user(db, Role.TELLER)

    response = client.post(
        URL, json={**NEW_CUSTOMER, "phone": "abc"}, headers=auth_headers(teller)
    )

    assert response.status_code == 422


def test_teller_can_list_customers(client: TestClient, db: Session) -> None:
    teller = create_user(db, Role.TELLER)
    make_customer(db)

    response = client.get(URL, headers=auth_headers(teller))

    assert response.status_code == 200
    national_ids = [customer["national_id"] for customer in response.json()]
    assert "ET1234567" in national_ids


def test_customer_cannot_list_customers(client: TestClient, db: Session) -> None:
    user = create_user(db, Role.CUSTOMER)

    assert client.get(URL, headers=auth_headers(user)).status_code == 403


def test_teller_can_get_customer_by_id(client: TestClient, db: Session) -> None:
    teller = create_user(db, Role.TELLER)
    customer = make_customer(db)

    response = client.get(f"{URL}/{customer.id}", headers=auth_headers(teller))

    assert response.status_code == 200
    assert response.json()["first_name"] == "Abebe"


def test_get_missing_customer_returns_404(client: TestClient, db: Session) -> None:
    teller = create_user(db, Role.TELLER)

    response = client.get(f"{URL}/{uuid.uuid4()}", headers=auth_headers(teller))

    assert response.status_code == 404


def test_teller_can_update_contact_details(client: TestClient, db: Session) -> None:
    teller = create_user(db, Role.TELLER)
    customer = make_customer(db)

    response = client.patch(
        f"{URL}/{customer.id}",
        json={"phone": "+251922334455"},
        headers=auth_headers(teller),
    )

    assert response.status_code == 200
    assert response.json()["phone"] == "+251922334455"
    assert response.json()["national_id"] == "ET1234567"


def test_teller_cannot_change_kyc_status(client: TestClient, db: Session) -> None:
    teller = create_user(db, Role.TELLER)
    customer = make_customer(db)

    response = client.patch(
        f"{URL}/{customer.id}/kyc",
        json={"kyc_status": "verified"},
        headers=auth_headers(teller),
    )

    assert response.status_code == 403


def test_manager_can_verify_kyc(client: TestClient, db: Session) -> None:
    manager = create_user(db, Role.MANAGER)
    customer = make_customer(db)

    response = client.patch(
        f"{URL}/{customer.id}/kyc",
        json={"kyc_status": "verified"},
        headers=auth_headers(manager),
    )

    assert response.status_code == 200
    assert response.json()["kyc_status"] == "verified"


def test_invalid_kyc_value_returns_422(client: TestClient, db: Session) -> None:
    manager = create_user(db, Role.MANAGER)
    customer = make_customer(db)

    response = client.patch(
        f"{URL}/{customer.id}/kyc",
        json={"kyc_status": "approved-ish"},
        headers=auth_headers(manager),
    )

    assert response.status_code == 422


def test_customer_can_view_own_profile(client: TestClient, db: Session) -> None:
    user = create_user(db, Role.CUSTOMER)
    make_customer(db, user_id=user.id)

    response = client.get(f"{URL}/me", headers=auth_headers(user))

    assert response.status_code == 200
    assert response.json()["user_id"] == str(user.id)


def test_user_without_profile_gets_404_on_me(client: TestClient, db: Session) -> None:
    user = create_user(db, Role.CUSTOMER)

    response = client.get(f"{URL}/me", headers=auth_headers(user))

    assert response.status_code == 404
