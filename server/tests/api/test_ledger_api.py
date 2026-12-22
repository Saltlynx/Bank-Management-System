import uuid

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.enums import Role
from tests.factories import (
    auth_headers,
    create_account,
    create_customer,
    create_user,
    fund_account,
)


def url(account_id: uuid.UUID) -> str:
    return f"/api/v1/ledger/accounts/{account_id}/entries"


def test_customer_can_see_own_entries(client: TestClient, db: Session) -> None:
    user = create_user(db, Role.CUSTOMER)
    account = create_account(db, create_customer(db, user_id=user.id).id)
    fund_account(db, account, "75.00")

    response = client.get(url(account.id), headers=auth_headers(user))

    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0]["entry_type"] == "credit"
    assert body[0]["amount"] == "75.00"
    assert body[0]["balance_after"] == "75.00"


def test_customer_cannot_see_someone_elses_entries(
    client: TestClient, db: Session
) -> None:
    user = create_user(db, Role.CUSTOMER)
    create_customer(db, national_id="ET1111111", user_id=user.id)
    other = create_account(db, create_customer(db, national_id="ET2222222").id)
    fund_account(db, other, "10.00")

    response = client.get(url(other.id), headers=auth_headers(user))

    assert response.status_code == 404


def test_teller_can_see_any_account_entries(client: TestClient, db: Session) -> None:
    teller = create_user(db, Role.TELLER)
    account = create_account(db, create_customer(db).id)
    fund_account(db, account, "10.00")

    response = client.get(url(account.id), headers=auth_headers(teller))

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_entries_without_token_are_rejected(client: TestClient) -> None:
    assert client.get(url(uuid.uuid4())).status_code == 401


def test_entries_limit_must_be_valid(client: TestClient, db: Session) -> None:
    teller = create_user(db, Role.TELLER)
    account = create_account(db, create_customer(db).id)

    response = client.get(f"{url(account.id)}?limit=0", headers=auth_headers(teller))

    assert response.status_code == 422
