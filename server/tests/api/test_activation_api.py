import re

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.enums import KYCStatus, Role
from tests.factories import auth_headers, create_customer, create_user

EMAIL = "new.customer@bank.com"
PASSWORD = "Brand-new Pass9"


def send(client: TestClient, teller, customer):
    return client.post(
        f"/api/v1/customers/{customer.id}/send-activation",
        headers=auth_headers(teller),
    )


def code_from(outbox: list) -> str:
    match = re.search(r"\b(\d{6})\b", outbox[-1][2])
    assert match, "no code in the email"
    return match.group(1)


def activate(
    client: TestClient,
    code: str,
    password: str = PASSWORD,
    email: str = EMAIL,
):
    return client.post(
        "/api/v1/auth/activate",
        json={
            "email": email,
            "code": code,
            "password": password,
        },
    )


def login(client: TestClient, password: str = PASSWORD):
    return client.post(
        "/api/v1/auth/login",
        json={"email": EMAIL, "password": password},
    )


def test_staff_send_a_code_and_the_customer_activates(
    client: TestClient, db: Session, outbox: list
) -> None:
    teller = create_user(db, Role.TELLER)
    customer = create_customer(db, email=EMAIL)

    response = send(client, teller, customer)

    assert response.status_code == 202
    assert response.json()["message"] == "An activation code was sent to n***@bank.com."
    assert outbox[-1][0] == EMAIL
    assert "/activate?email=" in outbox[-1][2]
    assert login(client, "anything").status_code == 401  # nobody can log in yet

    assert activate(client, code_from(outbox)).status_code == 204

    tokens = login(client)
    assert tokens.status_code == 200
    headers = {"Authorization": f"Bearer {tokens.json()['access_token']}"}
    profile = client.get("/api/v1/customers/me", headers=headers)
    assert profile.json()["id"] == str(customer.id)


def test_a_wrong_code_does_not_activate(
    client: TestClient, db: Session, outbox: list
) -> None:
    teller = create_user(db, Role.TELLER)
    send(client, teller, create_customer(db, email=EMAIL))
    code = code_from(outbox)
    wrong = "000000" if code != "000000" else "111111"

    assert activate(client, wrong).status_code == 400
    assert login(client).status_code == 401


def test_a_weak_password_does_not_use_up_the_code(
    client: TestClient, db: Session, outbox: list
) -> None:
    teller = create_user(db, Role.TELLER)
    send(client, teller, create_customer(db, email=EMAIL))
    code = code_from(outbox)

    assert activate(client, code, "weak").status_code == 400
    assert activate(client, code).status_code == 204


def test_an_unverified_customer_cannot_be_activated(
    client: TestClient, db: Session, outbox: list
) -> None:
    teller = create_user(db, Role.TELLER)
    customer = create_customer(db, email=EMAIL, kyc_status=KYCStatus.PENDING)

    assert send(client, teller, customer).status_code == 400
    assert outbox == []


def test_a_customer_without_an_email_cannot_be_activated(
    client: TestClient, db: Session
) -> None:
    teller = create_user(db, Role.TELLER)

    assert send(client, teller, create_customer(db)).status_code == 400


def test_a_customer_with_a_live_login_is_a_conflict(
    client: TestClient, db: Session
) -> None:
    teller = create_user(db, Role.TELLER)
    owner = create_user(db, Role.CUSTOMER)
    customer = create_customer(db, user_id=owner.id, email=EMAIL)

    assert send(client, teller, customer).status_code == 409


def test_an_email_used_by_another_login_is_a_conflict(
    client: TestClient, db: Session
) -> None:
    teller = create_user(db, Role.TELLER)
    create_user(db, Role.CUSTOMER, email=EMAIL)

    assert send(client, teller, create_customer(db, email=EMAIL)).status_code == 409


def test_asking_again_at_once_is_refused(
    client: TestClient, db: Session, outbox: list
) -> None:
    teller = create_user(db, Role.TELLER)
    customer = create_customer(db, email=EMAIL)
    send(client, teller, customer)

    assert send(client, teller, customer).status_code == 429
    assert len(outbox) == 1


def test_customers_cannot_send_activation_codes(
    client: TestClient, db: Session
) -> None:
    user = create_user(db, Role.CUSTOMER)
    customer = create_customer(db, email=EMAIL)

    assert send(client, user, customer).status_code == 403


def test_staff_logins_cannot_be_activated_this_way(
    client: TestClient, db: Session
) -> None:
    teller = create_user(db, Role.TELLER)

    assert activate(client, "123456", email=teller.email).status_code == 400


def test_an_active_login_cannot_be_activated_again(
    client: TestClient, db: Session, outbox: list
) -> None:
    teller = create_user(db, Role.TELLER)
    send(client, teller, create_customer(db, email=EMAIL))
    code = code_from(outbox)
    activate(client, code)

    assert activate(client, code, "Another-Pass77").status_code == 400


def test_an_email_is_saved_in_lower_case(client: TestClient, db: Session) -> None:
    teller = create_user(db, Role.TELLER)

    response = client.post(
        "/api/v1/customers",
        json={
            "first_name": "Abebe",
            "last_name": "Kebede",
            "date_of_birth": "1990-05-17",
            "national_id": "ET1234567",
            "phone": "0911223344",
            "address": "Bole, Addis Ababa",
            "email": "Abebe.K@Bank.COM",
        },
        headers=auth_headers(teller),
    )

    assert response.status_code == 201
    assert response.json()["email"] == "abebe.k@bank.com"
