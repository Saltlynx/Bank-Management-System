import re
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

URL = "/api/v1/transactions/transfer"


def setup(db: Session, balance: str = "20000.00"):
    user = create_user(db, Role.CUSTOMER)
    mine = create_account(db, create_customer(db, "ET1111111", user_id=user.id).id)
    other = create_account(db, create_customer(db, "ET2222222").id)
    fund_account(db, mine, balance)
    return user, mine, other


def payload(mine, other, amount: str = "15000.00") -> dict[str, str]:
    return {
        "source_account_id": str(mine.id),
        "destination_account_id": str(other.id),
        "amount": amount,
    }


def send(client: TestClient, user, body, key: str = "key-12345678", code=None):
    headers = {**auth_headers(user), "Idempotency-Key": key}
    if code:
        headers["X-Step-Up-Code"] = code
    return client.post(URL, json=body, headers=headers)


def ask(client: TestClient, user, body, outbox: list) -> str:
    response = client.post(f"{URL}/step-up", json=body, headers=auth_headers(user))
    assert response.status_code == 202
    match = re.search(r"\b(\d{6})\b", outbox[-1][2])
    assert match, "no code in the email"
    return match.group(1)


def test_a_large_transfer_without_a_code_is_refused(
    client: TestClient, db: Session
) -> None:
    user, mine, other = setup(db)

    response = send(client, user, payload(mine, other))

    assert response.status_code == 428
    assert response.json()["error"]["code"] == "step_up_required"
    db.refresh(mine)
    assert mine.balance == Decimal("20000.00")


def test_a_transfer_below_the_limit_needs_no_code(
    client: TestClient, db: Session
) -> None:
    user, mine, other = setup(db)

    assert send(client, user, payload(mine, other, "9999.99")).status_code == 201


def test_the_emailed_code_lets_the_transfer_through(
    client: TestClient, db: Session, outbox: list
) -> None:
    user, mine, other = setup(db)
    body = payload(mine, other)

    code = ask(client, user, body, outbox)
    response = send(client, user, body, code=code)

    assert response.status_code == 201
    db.refresh(mine)
    assert mine.balance == Decimal("5000.00")
    email_text = outbox[0][2]
    assert other.account_number not in email_text  # only the last 4 digits
    assert f"****{other.account_number[-4:]}" in email_text


def test_a_code_cannot_be_used_twice(
    client: TestClient, db: Session, outbox: list
) -> None:
    user, mine, other = setup(db, "40000.00")
    body = payload(mine, other)
    code = ask(client, user, body, outbox)
    send(client, user, body, key="first-key-0001", code=code)

    again = send(client, user, body, key="second-key-001", code=code)

    assert again.status_code == 400
    db.refresh(mine)
    assert mine.balance == Decimal("25000.00")


def test_a_code_only_works_for_the_transfer_it_was_made_for(
    client: TestClient, db: Session, outbox: list
) -> None:
    user, mine, other = setup(db)
    code = ask(client, user, payload(mine, other, "15000.00"), outbox)

    bigger = send(client, user, payload(mine, other, "16000.00"), code=code)
    assert bigger.status_code == 400
    db.refresh(mine)
    assert mine.balance == Decimal("20000.00")

    exact = send(client, user, payload(mine, other, "15000.00"), code=code)
    assert exact.status_code == 201


def test_a_wrong_code_is_refused(client: TestClient, db: Session, outbox: list) -> None:
    user, mine, other = setup(db)
    body = payload(mine, other)
    code = ask(client, user, body, outbox)
    wrong = "000000" if code != "000000" else "111111"

    assert send(client, user, body, code=wrong).status_code == 400


def test_a_retry_of_a_finished_transfer_needs_no_new_code(
    client: TestClient, db: Session, outbox: list
) -> None:
    user, mine, other = setup(db)
    body = payload(mine, other)
    code = ask(client, user, body, outbox)
    first = send(client, user, body, code=code)

    retry = send(client, user, body)  # same key, no code

    assert retry.status_code == 201
    assert retry.json()["id"] == first.json()["id"]
    db.refresh(mine)
    assert mine.balance == Decimal("5000.00")


def test_a_failed_transfer_does_not_burn_the_code(
    client: TestClient, db: Session, outbox: list
) -> None:
    user, mine, other = setup(db, "12000.00")
    body = payload(mine, other)
    code = ask(client, user, body, outbox)

    short = send(client, user, body, code=code)
    assert short.status_code == 422

    fund_account(db, mine, "10000.00")
    retry = send(client, user, body, code=code)
    assert retry.status_code == 201


def test_asking_for_a_code_when_none_is_needed_is_refused(
    client: TestClient, db: Session
) -> None:
    user, mine, other = setup(db)

    response = client.post(
        f"{URL}/step-up",
        json=payload(mine, other, "50.00"),
        headers=auth_headers(user),
    )

    assert response.status_code == 400


def test_no_code_for_someone_elses_account(
    client: TestClient, db: Session, outbox: list
) -> None:
    user, mine, other = setup(db)
    stranger = create_user(db, Role.CUSTOMER, email="stranger.test@bank.com")

    response = client.post(
        f"{URL}/step-up",
        json=payload(mine, other),
        headers=auth_headers(stranger),
    )

    assert response.status_code == 404
    assert outbox == []


def test_staff_transfers_do_not_use_this_code(client: TestClient, db: Session) -> None:
    _user, mine, other = setup(db)
    teller = create_user(db, Role.TELLER)

    assert send(client, teller, payload(mine, other)).status_code == 201
