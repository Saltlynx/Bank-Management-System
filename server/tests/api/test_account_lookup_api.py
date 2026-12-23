from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.enums import Role
from app.utils.account_number import generate_account_number
from tests.factories import (
    auth_headers,
    create_account,
    create_customer,
    create_user,
)


def url(number: str) -> str:
    return f"/api/v1/accounts/lookup/{number}"


def test_customer_can_look_up_any_account_by_number(
    client: TestClient, db: Session
) -> None:
    user = create_user(db, Role.CUSTOMER)
    other = create_account(db, create_customer(db, "ET2222222").id)

    response = client.get(url(other.account_number), headers=auth_headers(user))

    assert response.status_code == 200
    assert response.json() == {
        "id": str(other.id),
        "account_number": other.account_number,
    }


def test_lookup_exposes_nothing_else(client: TestClient, db: Session) -> None:
    user = create_user(db, Role.CUSTOMER)
    other = create_account(db, create_customer(db, "ET2222222").id)

    body = client.get(url(other.account_number), headers=auth_headers(user)).json()

    assert set(body) == {"id", "account_number"}


def test_lookup_requires_a_token(client: TestClient) -> None:
    assert client.get(url(generate_account_number())).status_code == 401


def test_unknown_number_returns_404(client: TestClient, db: Session) -> None:
    user = create_user(db, Role.CUSTOMER)

    response = client.get(url(generate_account_number()), headers=auth_headers(user))

    assert response.status_code == 404


def test_malformed_number_returns_404(client: TestClient, db: Session) -> None:
    user = create_user(db, Role.CUSTOMER)

    response = client.get(url("abc"), headers=auth_headers(user))

    assert response.status_code == 404


def test_lookup_is_rate_limited(client: TestClient, db: Session) -> None:
    user = create_user(db, Role.CUSTOMER)
    headers = auth_headers(user)
    number = generate_account_number()

    statuses = [client.get(url(number), headers=headers).status_code for _ in range(31)]

    assert statuses[:30] == [404] * 30
    assert statuses[30] == 429
