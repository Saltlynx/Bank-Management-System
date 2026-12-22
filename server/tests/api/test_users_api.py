import uuid

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.enums import Role
from tests.factories import PASSWORD, auth_headers, create_user

URL = "/api/v1/users"

NEW_USER = {
    "email": "new.person@bank.com",
    "full_name": "New Person",
    "password": PASSWORD,
    "role": "teller",
}


def test_admin_can_create_user(client: TestClient, db: Session) -> None:
    admin = create_user(db, Role.ADMIN)

    response = client.post(URL, json=NEW_USER, headers=auth_headers(admin))

    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "new.person@bank.com"
    assert body["role"] == "teller"
    assert "password" not in body
    assert "password_hash" not in body


def test_customer_cannot_create_user(client: TestClient, db: Session) -> None:
    customer = create_user(db, Role.CUSTOMER)

    response = client.post(URL, json=NEW_USER, headers=auth_headers(customer))

    assert response.status_code == 403


def test_create_user_without_token_is_rejected(client: TestClient) -> None:
    assert client.post(URL, json=NEW_USER).status_code == 401


def test_duplicate_email_returns_409(client: TestClient, db: Session) -> None:
    admin = create_user(db, Role.ADMIN)
    headers = auth_headers(admin)
    client.post(URL, json=NEW_USER, headers=headers)

    response = client.post(URL, json=NEW_USER, headers=headers)

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "conflict"


def test_short_password_returns_422(client: TestClient, db: Session) -> None:
    admin = create_user(db, Role.ADMIN)

    response = client.post(
        URL, json={**NEW_USER, "password": "short"}, headers=auth_headers(admin)
    )

    assert response.status_code == 422


def test_admin_can_list_users(client: TestClient, db: Session) -> None:
    admin = create_user(db, Role.ADMIN)
    create_user(db, Role.TELLER)

    response = client.get(URL, headers=auth_headers(admin))

    assert response.status_code == 200
    emails = [user["email"] for user in response.json()]
    assert "admin.test@bank.com" in emails
    assert "teller.test@bank.com" in emails


def test_customer_cannot_list_users(client: TestClient, db: Session) -> None:
    customer = create_user(db, Role.CUSTOMER)

    assert client.get(URL, headers=auth_headers(customer)).status_code == 403


def test_list_limit_must_be_valid(client: TestClient, db: Session) -> None:
    admin = create_user(db, Role.ADMIN)

    response = client.get(f"{URL}?limit=0", headers=auth_headers(admin))

    assert response.status_code == 422


def test_admin_can_get_user_by_id(client: TestClient, db: Session) -> None:
    admin = create_user(db, Role.ADMIN)
    teller = create_user(db, Role.TELLER)

    response = client.get(f"{URL}/{teller.id}", headers=auth_headers(admin))

    assert response.status_code == 200
    assert response.json()["email"] == "teller.test@bank.com"


def test_get_missing_user_returns_404(client: TestClient, db: Session) -> None:
    admin = create_user(db, Role.ADMIN)

    response = client.get(f"{URL}/{uuid.uuid4()}", headers=auth_headers(admin))

    assert response.status_code == 404


def test_admin_can_change_role(client: TestClient, db: Session) -> None:
    admin = create_user(db, Role.ADMIN)
    customer = create_user(db, Role.CUSTOMER)

    response = client.patch(
        f"{URL}/{customer.id}", json={"role": "manager"}, headers=auth_headers(admin)
    )

    assert response.status_code == 200
    assert response.json()["role"] == "manager"


def test_deactivated_user_token_stops_working(client: TestClient, db: Session) -> None:
    admin = create_user(db, Role.ADMIN)
    teller = create_user(db, Role.TELLER)
    teller_headers = auth_headers(teller)
    assert client.get("/api/v1/auth/me", headers=teller_headers).status_code == 200

    response = client.patch(
        f"{URL}/{teller.id}", json={"is_active": False}, headers=auth_headers(admin)
    )

    assert response.status_code == 200
    assert response.json()["is_active"] is False
    assert client.get("/api/v1/auth/me", headers=teller_headers).status_code == 401


def test_admin_cannot_deactivate_self(client: TestClient, db: Session) -> None:
    admin = create_user(db, Role.ADMIN)

    response = client.patch(
        f"{URL}/{admin.id}", json={"is_active": False}, headers=auth_headers(admin)
    )

    assert response.status_code == 403


def test_admin_cannot_change_own_role(client: TestClient, db: Session) -> None:
    admin = create_user(db, Role.ADMIN)

    response = client.patch(
        f"{URL}/{admin.id}", json={"role": "customer"}, headers=auth_headers(admin)
    )

    assert response.status_code == 403
