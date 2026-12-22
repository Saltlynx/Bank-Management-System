import uuid
from datetime import UTC, datetime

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
    return f"/api/v1/reports/accounts/{account_id}/statement"


def today_params() -> dict[str, str]:
    today = str(datetime.now(UTC).date())
    return {"date_from": today, "date_to": today}


def test_teller_can_get_a_statement(client: TestClient, db: Session) -> None:
    teller = create_user(db, Role.TELLER)
    account = create_account(db, create_customer(db).id)
    fund_account(db, account, "100.00")

    response = client.get(
        url(account.id), params=today_params(), headers=auth_headers(teller)
    )

    assert response.status_code == 200
    body = response.json()
    assert body["account_number"] == account.account_number
    assert body["summary"]["opening_balance"] == "0.00"
    assert body["summary"]["total_credits"] == "100.00"
    assert body["summary"]["closing_balance"] == "100.00"
    assert body["summary"]["entry_count"] == 1
    assert len(body["entries"]) == 1


def test_customer_can_get_own_statement(client: TestClient, db: Session) -> None:
    user = create_user(db, Role.CUSTOMER)
    account = create_account(db, create_customer(db, user_id=user.id).id)
    fund_account(db, account, "40.00")

    response = client.get(
        url(account.id), params=today_params(), headers=auth_headers(user)
    )

    assert response.status_code == 200
    assert response.json()["summary"]["closing_balance"] == "40.00"


def test_customer_cannot_get_someone_elses_statement(
    client: TestClient, db: Session
) -> None:
    user = create_user(db, Role.CUSTOMER)
    create_customer(db, "ET1111111", user_id=user.id)
    other = create_account(db, create_customer(db, "ET2222222").id)

    response = client.get(
        url(other.id), params=today_params(), headers=auth_headers(user)
    )

    assert response.status_code == 404


def test_statement_requires_a_token(client: TestClient) -> None:
    response = client.get(url(uuid.uuid4()), params=today_params())

    assert response.status_code == 401


def test_missing_dates_return_422(client: TestClient, db: Session) -> None:
    teller = create_user(db, Role.TELLER)
    account = create_account(db, create_customer(db).id)

    response = client.get(url(account.id), headers=auth_headers(teller))

    assert response.status_code == 422


def test_reversed_dates_return_400(client: TestClient, db: Session) -> None:
    teller = create_user(db, Role.TELLER)
    account = create_account(db, create_customer(db).id)

    response = client.get(
        url(account.id),
        params={"date_from": "2026-02-01", "date_to": "2026-01-01"},
        headers=auth_headers(teller),
    )

    assert response.status_code == 400


def test_invalid_date_format_returns_422(client: TestClient, db: Session) -> None:
    teller = create_user(db, Role.TELLER)
    account = create_account(db, create_customer(db).id)

    response = client.get(
        url(account.id),
        params={"date_from": "yesterday", "date_to": "today"},
        headers=auth_headers(teller),
    )

    assert response.status_code == 422
