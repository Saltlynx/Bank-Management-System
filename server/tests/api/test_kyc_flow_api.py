from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.enums import KYCStatus, Role
from tests.factories import auth_headers, create_customer, create_user

CUSTOMERS = "/api/v1/customers"
NOTIFICATIONS = "/api/v1/notifications"


def test_teller_submits_and_the_manager_gets_the_notification(
    client: TestClient, db: Session
) -> None:
    teller = create_user(db, Role.TELLER)
    manager = create_user(db, Role.MANAGER)
    customer = create_customer(db, kyc_status=KYCStatus.PENDING)

    response = client.post(
        f"{CUSTOMERS}/{customer.id}/submit-kyc", headers=auth_headers(teller)
    )

    assert response.status_code == 200
    assert response.json()["kyc_status"] == "submitted"
    inbox = client.get(NOTIFICATIONS, headers=auth_headers(manager)).json()
    assert [n["type"] for n in inbox] == ["kyc.submitted"]
    assert inbox[0]["data"]["link"] == f"/customers/{customer.id}"


def test_the_manager_decision_comes_back_to_the_teller(
    client: TestClient, db: Session
) -> None:
    teller = create_user(db, Role.TELLER)
    manager = create_user(db, Role.MANAGER)
    customer = create_customer(db, kyc_status=KYCStatus.PENDING)
    client.post(f"{CUSTOMERS}/{customer.id}/submit-kyc", headers=auth_headers(teller))

    response = client.patch(
        f"{CUSTOMERS}/{customer.id}/kyc",
        json={"kyc_status": "rejected", "note": "ID photo is blurry"},
        headers=auth_headers(manager),
    )

    assert response.status_code == 200
    assert response.json()["kyc_note"] == "ID photo is blurry"
    inbox = client.get(NOTIFICATIONS, headers=auth_headers(teller)).json()
    assert [n["type"] for n in inbox] == ["kyc.rejected"]
    assert "ID photo is blurry" in inbox[0]["body"]


def test_customers_cannot_submit_for_verification(
    client: TestClient, db: Session
) -> None:
    user = create_user(db, Role.CUSTOMER)
    customer = create_customer(db, kyc_status=KYCStatus.PENDING)

    response = client.post(
        f"{CUSTOMERS}/{customer.id}/submit-kyc", headers=auth_headers(user)
    )

    assert response.status_code == 403


def test_submitting_twice_returns_409(client: TestClient, db: Session) -> None:
    teller = create_user(db, Role.TELLER)
    customer = create_customer(db, kyc_status=KYCStatus.PENDING)
    url = f"{CUSTOMERS}/{customer.id}/submit-kyc"
    client.post(url, headers=auth_headers(teller))

    assert client.post(url, headers=auth_headers(teller)).status_code == 409


def test_submitted_cannot_be_forced_through_the_review_endpoint(
    client: TestClient, db: Session
) -> None:
    manager = create_user(db, Role.MANAGER)
    customer = create_customer(db, kyc_status=KYCStatus.PENDING)

    response = client.patch(
        f"{CUSTOMERS}/{customer.id}/kyc",
        json={"kyc_status": "submitted"},
        headers=auth_headers(manager),
    )

    assert response.status_code == 400


def test_queue_can_be_filtered_by_status(client: TestClient, db: Session) -> None:
    teller = create_user(db, Role.TELLER)
    waiting = create_customer(db, "ET1111111", kyc_status=KYCStatus.PENDING)
    create_customer(db, "ET2222222", kyc_status=KYCStatus.PENDING)
    client.post(f"{CUSTOMERS}/{waiting.id}/submit-kyc", headers=auth_headers(teller))

    response = client.get(
        CUSTOMERS, params={"kyc_status": "submitted"}, headers=auth_headers(teller)
    )

    assert [c["id"] for c in response.json()] == [str(waiting.id)]


def test_phone_search_works_through_the_api(client: TestClient, db: Session) -> None:
    teller = create_user(db, Role.TELLER)
    customer = create_customer(db)  # the factory phone is +251911223344

    for text in ("0911223344", "911223344", "+251911223344", "251911223344"):
        response = client.get(
            CUSTOMERS, params={"q": text}, headers=auth_headers(teller)
        )
        assert [c["id"] for c in response.json()] == [str(customer.id)], text

    none = client.get(CUSTOMERS, params={"q": "0922"}, headers=auth_headers(teller))
    assert none.json() == []


def test_a_phone_in_any_format_is_saved_normalized(
    client: TestClient, db: Session
) -> None:
    teller = create_user(db, Role.TELLER)

    response = client.post(
        CUSTOMERS,
        json={
            "first_name": "Abebe",
            "last_name": "Kebede",
            "date_of_birth": "1990-05-17",
            "national_id": "ET1234567",
            "phone": "0911 22 33 44",
            "address": "Bole, Addis Ababa",
        },
        headers=auth_headers(teller),
    )

    assert response.status_code == 201
    assert response.json()["phone"] == "+251911223344"
