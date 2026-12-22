import uuid
from decimal import Decimal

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

URL = "/api/v1/transactions"


def keyed(user, key: str = "key-12345678") -> dict[str, str]:
    return {**auth_headers(user), "Idempotency-Key": key}


def test_teller_can_deposit(client: TestClient, db: Session) -> None:
    teller = create_user(db, Role.TELLER)
    account = create_account(db, create_customer(db).id)

    response = client.post(
        f"{URL}/deposit",
        json={"account_id": str(account.id), "amount": "100.00"},
        headers=keyed(teller),
    )

    assert response.status_code == 201
    assert response.json()["transaction_type"] == "deposit"
    db.refresh(account)
    assert account.balance == Decimal("100.00")


def test_customer_cannot_deposit(client: TestClient, db: Session) -> None:
    user = create_user(db, Role.CUSTOMER)
    account = create_account(db, create_customer(db).id)

    response = client.post(
        f"{URL}/deposit",
        json={"account_id": str(account.id), "amount": "100.00"},
        headers=keyed(user),
    )

    assert response.status_code == 403


def test_missing_idempotency_key_is_rejected(client: TestClient, db: Session) -> None:
    teller = create_user(db, Role.TELLER)
    account = create_account(db, create_customer(db).id)

    response = client.post(
        f"{URL}/deposit",
        json={"account_id": str(account.id), "amount": "100.00"},
        headers=auth_headers(teller),
    )

    assert response.status_code == 422


def test_retry_with_same_key_does_not_move_money_twice(
    client: TestClient, db: Session
) -> None:
    teller = create_user(db, Role.TELLER)
    account = create_account(db, create_customer(db).id)
    body = {"account_id": str(account.id), "amount": "100.00"}

    first = client.post(f"{URL}/deposit", json=body, headers=keyed(teller))
    second = client.post(f"{URL}/deposit", json=body, headers=keyed(teller))

    assert first.status_code == 201
    assert second.status_code == 201
    assert first.json()["id"] == second.json()["id"]
    db.refresh(account)
    assert account.balance == Decimal("100.00")


def test_same_key_with_different_body_returns_409(
    client: TestClient, db: Session
) -> None:
    teller = create_user(db, Role.TELLER)
    account = create_account(db, create_customer(db).id)
    headers = keyed(teller)
    client.post(
        f"{URL}/deposit",
        json={"account_id": str(account.id), "amount": "100.00"},
        headers=headers,
    )

    response = client.post(
        f"{URL}/deposit",
        json={"account_id": str(account.id), "amount": "999.00"},
        headers=headers,
    )

    assert response.status_code == 409
    db.refresh(account)
    assert account.balance == Decimal("100.00")


def test_same_amount_written_differently_counts_as_a_retry(
    client: TestClient, db: Session
) -> None:
    teller = create_user(db, Role.TELLER)
    account = create_account(db, create_customer(db).id)
    headers = keyed(teller)

    first = client.post(
        f"{URL}/deposit",
        json={"account_id": str(account.id), "amount": "10"},
        headers=headers,
    )
    second = client.post(
        f"{URL}/deposit",
        json={"account_id": str(account.id), "amount": "10.00"},
        headers=headers,
    )

    assert first.json()["id"] == second.json()["id"]


def test_failed_request_does_not_burn_the_key(client: TestClient, db: Session) -> None:
    teller = create_user(db, Role.TELLER)
    account = create_account(db, create_customer(db).id)
    headers = keyed(teller)
    body = {"account_id": str(account.id), "amount": "50.00"}

    failed = client.post(f"{URL}/withdraw", json=body, headers=headers)
    assert failed.status_code == 422
    assert failed.json()["error"]["code"] == "insufficient_funds"

    fund_account(db, account, "100.00")
    retry = client.post(f"{URL}/withdraw", json=body, headers=headers)

    assert retry.status_code == 201
    db.refresh(account)
    assert account.balance == Decimal("50.00")


def test_customer_can_transfer_from_own_account(
    client: TestClient, db: Session
) -> None:
    user = create_user(db, Role.CUSTOMER)
    mine = create_account(db, create_customer(db, "ET1111111", user_id=user.id).id)
    other = create_account(db, create_customer(db, "ET2222222").id)
    fund_account(db, mine, "100.00")

    response = client.post(
        f"{URL}/transfer",
        json={
            "source_account_id": str(mine.id),
            "destination_account_id": str(other.id),
            "amount": "40.00",
        },
        headers=keyed(user),
    )

    assert response.status_code == 201
    db.refresh(mine)
    db.refresh(other)
    assert mine.balance == Decimal("60.00")
    assert other.balance == Decimal("40.00")


def test_customer_cannot_transfer_from_someone_elses_account(
    client: TestClient, db: Session
) -> None:
    user = create_user(db, Role.CUSTOMER)
    create_customer(db, "ET1111111", user_id=user.id)
    victim = create_account(db, create_customer(db, "ET2222222").id)
    own = create_account(db, create_customer(db, "ET3333333").id)
    fund_account(db, victim, "100.00")

    response = client.post(
        f"{URL}/transfer",
        json={
            "source_account_id": str(victim.id),
            "destination_account_id": str(own.id),
            "amount": "40.00",
        },
        headers=keyed(user),
    )

    assert response.status_code == 404
    db.refresh(victim)
    assert victim.balance == Decimal("100.00")


def test_transfer_to_same_account_returns_422(client: TestClient, db: Session) -> None:
    teller = create_user(db, Role.TELLER)
    account = create_account(db, create_customer(db).id)

    response = client.post(
        f"{URL}/transfer",
        json={
            "source_account_id": str(account.id),
            "destination_account_id": str(account.id),
            "amount": "1.00",
        },
        headers=keyed(teller),
    )

    assert response.status_code == 422


def test_transfer_without_token_is_rejected(client: TestClient) -> None:
    response = client.post(
        f"{URL}/transfer",
        json={
            "source_account_id": str(uuid.uuid4()),
            "destination_account_id": str(uuid.uuid4()),
            "amount": "1.00",
        },
        headers={"Idempotency-Key": "key-12345678"},
    )

    assert response.status_code == 401


def test_customer_sees_own_history_but_not_others(
    client: TestClient, db: Session
) -> None:
    user = create_user(db, Role.CUSTOMER)
    teller = create_user(db, Role.TELLER)
    mine = create_account(db, create_customer(db, "ET1111111", user_id=user.id).id)
    other = create_account(db, create_customer(db, "ET2222222").id)
    for account, key in ((mine, "key-mine-0001"), (other, "key-other-001")):
        client.post(
            f"{URL}/deposit",
            json={"account_id": str(account.id), "amount": "10.00"},
            headers=keyed(teller, key),
        )

    own = client.get(f"{URL}/accounts/{mine.id}", headers=auth_headers(user))
    foreign = client.get(f"{URL}/accounts/{other.id}", headers=auth_headers(user))

    assert own.status_code == 200
    assert len(own.json()) == 1
    assert foreign.status_code == 404


def test_customer_cannot_open_someone_elses_transaction(
    client: TestClient, db: Session
) -> None:
    user = create_user(db, Role.CUSTOMER)
    teller = create_user(db, Role.TELLER)
    create_customer(db, "ET1111111", user_id=user.id)
    other = create_account(db, create_customer(db, "ET2222222").id)
    created = client.post(
        f"{URL}/deposit",
        json={"account_id": str(other.id), "amount": "10.00"},
        headers=keyed(teller),
    ).json()

    response = client.get(f"{URL}/{created['id']}", headers=auth_headers(user))

    assert response.status_code == 404


def test_teller_can_open_any_transaction(client: TestClient, db: Session) -> None:
    teller = create_user(db, Role.TELLER)
    account = create_account(db, create_customer(db).id)
    created = client.post(
        f"{URL}/deposit",
        json={"account_id": str(account.id), "amount": "10.00"},
        headers=keyed(teller),
    ).json()

    response = client.get(f"{URL}/{created['id']}", headers=auth_headers(teller))

    assert response.status_code == 200
    assert response.json()["id"] == created["id"]
