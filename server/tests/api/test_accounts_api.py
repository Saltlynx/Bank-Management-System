import uuid
from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.enums import AccountType, KYCStatus, Role
from app.modules.accounts.models import Account
from app.modules.accounts.schemas import AccountCreate
from app.modules.accounts.service import AccountService
from tests.factories import auth_headers, create_customer, create_user

URL = "/api/v1/accounts"


def open_account(db: Session, customer_id: uuid.UUID) -> Account:
    data = AccountCreate(customer_id=customer_id, account_type=AccountType.SAVINGS)
    return AccountService(db).open_account(data)


def test_teller_can_open_account(client: TestClient, db: Session) -> None:
    teller = create_user(db, Role.TELLER)
    customer = create_customer(db)

    response = client.post(
        URL,
        json={"customer_id": str(customer.id), "account_type": "savings"},
        headers=auth_headers(teller),
    )

    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "active"
    assert body["balance"] == "0.00"
    assert len(body["account_number"]) == 12


def test_customer_cannot_open_account(client: TestClient, db: Session) -> None:
    user = create_user(db, Role.CUSTOMER)
    customer = create_customer(db)

    response = client.post(
        URL,
        json={"customer_id": str(customer.id), "account_type": "savings"},
        headers=auth_headers(user),
    )

    assert response.status_code == 403


def test_open_account_without_token_is_rejected(client: TestClient) -> None:
    response = client.post(
        URL, json={"customer_id": str(uuid.uuid4()), "account_type": "savings"}
    )

    assert response.status_code == 401


def test_unverified_customer_cannot_get_account(
    client: TestClient, db: Session
) -> None:
    teller = create_user(db, Role.TELLER)
    customer = create_customer(db, kyc_status=KYCStatus.PENDING)

    response = client.post(
        URL,
        json={"customer_id": str(customer.id), "account_type": "savings"},
        headers=auth_headers(teller),
    )

    assert response.status_code == 400


def test_open_account_for_missing_customer_returns_404(
    client: TestClient, db: Session
) -> None:
    teller = create_user(db, Role.TELLER)

    response = client.post(
        URL,
        json={"customer_id": str(uuid.uuid4()), "account_type": "savings"},
        headers=auth_headers(teller),
    )

    assert response.status_code == 404


def test_invalid_account_type_returns_422(client: TestClient, db: Session) -> None:
    teller = create_user(db, Role.TELLER)
    customer = create_customer(db)

    response = client.post(
        URL,
        json={"customer_id": str(customer.id), "account_type": "gold-plated"},
        headers=auth_headers(teller),
    )

    assert response.status_code == 422


def test_teller_can_list_accounts(client: TestClient, db: Session) -> None:
    teller = create_user(db, Role.TELLER)
    account = open_account(db, create_customer(db).id)

    response = client.get(URL, headers=auth_headers(teller))

    assert response.status_code == 200
    numbers = [item["account_number"] for item in response.json()]
    assert account.account_number in numbers


def test_customer_cannot_list_all_accounts(client: TestClient, db: Session) -> None:
    user = create_user(db, Role.CUSTOMER)

    assert client.get(URL, headers=auth_headers(user)).status_code == 403


def test_list_limit_must_be_valid(client: TestClient, db: Session) -> None:
    teller = create_user(db, Role.TELLER)

    response = client.get(f"{URL}?limit=0", headers=auth_headers(teller))

    assert response.status_code == 422


def test_me_returns_only_my_accounts(client: TestClient, db: Session) -> None:
    user = create_user(db, Role.CUSTOMER)
    mine = create_customer(db, national_id="ET1111111", user_id=user.id)
    other = create_customer(db, national_id="ET2222222")
    own_account = open_account(db, mine.id)
    open_account(db, other.id)

    response = client.get(f"{URL}/me", headers=auth_headers(user))

    assert response.status_code == 200
    assert [item["id"] for item in response.json()] == [str(own_account.id)]


def test_me_without_profile_returns_empty_list(client: TestClient, db: Session) -> None:
    user = create_user(db, Role.CUSTOMER)

    response = client.get(f"{URL}/me", headers=auth_headers(user))

    assert response.status_code == 200
    assert response.json() == []


def test_customer_can_view_own_account(client: TestClient, db: Session) -> None:
    user = create_user(db, Role.CUSTOMER)
    mine = create_customer(db, national_id="ET1111111", user_id=user.id)
    account = open_account(db, mine.id)

    response = client.get(f"{URL}/{account.id}", headers=auth_headers(user))

    assert response.status_code == 200
    assert response.json()["account_number"] == account.account_number


def test_customer_cannot_view_someone_elses_account(
    client: TestClient, db: Session
) -> None:
    user = create_user(db, Role.CUSTOMER)
    create_customer(db, national_id="ET1111111", user_id=user.id)
    other = create_customer(db, national_id="ET2222222")
    account = open_account(db, other.id)

    response = client.get(f"{URL}/{account.id}", headers=auth_headers(user))

    assert response.status_code == 404


def test_teller_can_view_any_account(client: TestClient, db: Session) -> None:
    teller = create_user(db, Role.TELLER)
    account = open_account(db, create_customer(db).id)

    response = client.get(f"{URL}/{account.id}", headers=auth_headers(teller))

    assert response.status_code == 200


def test_missing_account_returns_404(client: TestClient, db: Session) -> None:
    teller = create_user(db, Role.TELLER)

    response = client.get(f"{URL}/{uuid.uuid4()}", headers=auth_headers(teller))

    assert response.status_code == 404


def test_teller_can_list_a_customers_accounts(client: TestClient, db: Session) -> None:
    teller = create_user(db, Role.TELLER)
    customer = create_customer(db)
    open_account(db, customer.id)
    open_account(db, customer.id)

    response = client.get(f"{URL}/customer/{customer.id}", headers=auth_headers(teller))

    assert response.status_code == 200
    assert len(response.json()) == 2


def test_teller_cannot_change_account_status(client: TestClient, db: Session) -> None:
    teller = create_user(db, Role.TELLER)
    account = open_account(db, create_customer(db).id)

    response = client.patch(
        f"{URL}/{account.id}/status",
        json={"status": "frozen"},
        headers=auth_headers(teller),
    )

    assert response.status_code == 403


def test_manager_can_freeze_account(client: TestClient, db: Session) -> None:
    manager = create_user(db, Role.MANAGER)
    account = open_account(db, create_customer(db).id)

    response = client.patch(
        f"{URL}/{account.id}/status",
        json={"status": "frozen"},
        headers=auth_headers(manager),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "frozen"


def test_manager_can_close_empty_account(client: TestClient, db: Session) -> None:
    manager = create_user(db, Role.MANAGER)
    account = open_account(db, create_customer(db).id)

    response = client.patch(
        f"{URL}/{account.id}/status",
        json={"status": "closed"},
        headers=auth_headers(manager),
    )

    assert response.status_code == 200
    assert response.json()["status"] == "closed"


def test_account_with_money_cannot_be_closed(client: TestClient, db: Session) -> None:
    manager = create_user(db, Role.MANAGER)
    account = open_account(db, create_customer(db).id)
    account.balance = Decimal("10.00")
    db.flush()

    response = client.patch(
        f"{URL}/{account.id}/status",
        json={"status": "closed"},
        headers=auth_headers(manager),
    )

    assert response.status_code == 400


def test_closed_account_cannot_be_reopened(client: TestClient, db: Session) -> None:
    manager = create_user(db, Role.MANAGER)
    account = open_account(db, create_customer(db).id)
    headers = auth_headers(manager)
    client.patch(
        f"{URL}/{account.id}/status",
        json={"status": "closed"},
        headers=headers,
    )

    response = client.patch(
        f"{URL}/{account.id}/status", json={"status": "active"}, headers=headers
    )

    assert response.status_code == 400


def test_invalid_status_value_returns_422(client: TestClient, db: Session) -> None:
    manager = create_user(db, Role.MANAGER)
    account = open_account(db, create_customer(db).id)

    response = client.patch(
        f"{URL}/{account.id}/status",
        json={"status": "sleeping"},
        headers=auth_headers(manager),
    )

    assert response.status_code == 422
