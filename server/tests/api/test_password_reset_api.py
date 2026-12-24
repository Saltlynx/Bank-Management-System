import re

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.enums import Role
from app.modules.users.models import User
from tests.factories import PASSWORD, auth_headers, create_user

FORGOT = "/api/v1/auth/forgot-password"
RESET = "/api/v1/auth/reset-password"
LOGIN = "/api/v1/auth/login"
NEW_PASSWORD = "Brand-new Pass9"


def code_from(outbox: list[tuple[str, str, str]]) -> str:
    match = re.search(r"\b(\d{6})\b", outbox[-1][2])
    assert match, "no code found in the email"
    return match.group(1)


def login(client: TestClient, user: User, password: str):
    return client.post(LOGIN, json={"email": user.email, "password": password})


def ask(client: TestClient, user: User, outbox: list) -> str:
    assert client.post(FORGOT, json={"email": user.email}).status_code == 202
    return code_from(outbox)


def reset(client: TestClient, user: User, code: str, password: str = NEW_PASSWORD):
    return client.post(
        RESET, json={"email": user.email, "code": code, "new_password": password}
    )


def test_a_registered_email_gets_a_code(
    client: TestClient, db: Session, outbox: list
) -> None:
    user = create_user(db, Role.CUSTOMER)

    response = client.post(FORGOT, json={"email": user.email})

    assert response.status_code == 202
    assert len(outbox) == 1
    assert outbox[0][0] == user.email
    assert re.search(r"\b\d{6}\b", outbox[0][2])


def test_an_unknown_email_gets_the_same_answer_and_no_mail(
    client: TestClient, db: Session, outbox: list
) -> None:
    user = create_user(db, Role.CUSTOMER)
    known = client.post(FORGOT, json={"email": user.email})

    unknown = client.post(FORGOT, json={"email": "nobody@bank.com"})

    assert unknown.status_code == known.status_code == 202
    assert unknown.json() == known.json()
    assert len(outbox) == 1  # only the real user got a mail


def test_asking_twice_quickly_sends_one_mail_and_looks_the_same(
    client: TestClient, db: Session, outbox: list
) -> None:
    user = create_user(db, Role.CUSTOMER)

    first = client.post(FORGOT, json={"email": user.email})
    second = client.post(FORGOT, json={"email": user.email})

    assert first.status_code == second.status_code == 202
    assert len(outbox) == 1


def test_inactive_users_get_no_code(
    client: TestClient, db: Session, outbox: list
) -> None:
    user = create_user(db, Role.CUSTOMER)
    user.is_active = False
    db.flush()

    assert client.post(FORGOT, json={"email": user.email}).status_code == 202
    assert outbox == []


def test_reset_changes_the_password(
    client: TestClient, db: Session, outbox: list
) -> None:
    user = create_user(db, Role.CUSTOMER)
    code = ask(client, user, outbox)

    response = reset(client, user, code)

    assert response.status_code == 204
    assert login(client, user, NEW_PASSWORD).status_code == 200
    assert login(client, user, PASSWORD).status_code == 401


def test_a_code_cannot_be_used_twice(
    client: TestClient, db: Session, outbox: list
) -> None:
    user = create_user(db, Role.CUSTOMER)
    code = ask(client, user, outbox)
    reset(client, user, code)

    again = reset(client, user, code, "Another-Pass77")

    assert again.status_code == 400
    assert again.json()["error"]["message"] == "Invalid or expired code"


def test_wrong_code_returns_400(client: TestClient, db: Session, outbox: list) -> None:
    user = create_user(db, Role.CUSTOMER)
    code = ask(client, user, outbox)
    wrong = "000000" if code != "000000" else "111111"

    response = reset(client, user, wrong)

    assert response.status_code == 400
    assert login(client, user, PASSWORD).status_code == 200  # password unchanged


def test_unknown_email_gets_the_same_error_as_a_wrong_code(
    client: TestClient, db: Session
) -> None:
    response = client.post(
        RESET,
        json={
            "email": "nobody@bank.com",
            "code": "123456",
            "new_password": NEW_PASSWORD,
        },
    )

    assert response.status_code == 400
    assert response.json()["error"]["message"] == "Invalid or expired code"


def test_five_wrong_guesses_kill_the_code(
    client: TestClient, db: Session, outbox: list
) -> None:
    user = create_user(db, Role.CUSTOMER)
    code = ask(client, user, outbox)
    wrong = "000000" if code != "000000" else "111111"
    for _ in range(5):
        reset(client, user, wrong)

    assert reset(client, user, code).status_code == 400
    assert login(client, user, PASSWORD).status_code == 200


def test_a_weak_password_does_not_use_up_the_code(
    client: TestClient, db: Session, outbox: list
) -> None:
    user = create_user(db, Role.CUSTOMER)
    code = ask(client, user, outbox)

    assert reset(client, user, code, "weak").status_code == 400
    assert reset(client, user, code).status_code == 204


def test_reset_signs_out_every_session(
    client: TestClient, db: Session, outbox: list
) -> None:
    user = create_user(db, Role.CUSTOMER)
    tokens = login(client, user, PASSWORD).json()
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 200
    code = ask(client, user, outbox)

    reset(client, user, code)

    assert client.get("/api/v1/auth/me", headers=headers).status_code == 401


def test_reset_unlocks_a_locked_account(
    client: TestClient, db: Session, outbox: list
) -> None:
    user = create_user(db, Role.CUSTOMER)
    for _ in range(5):
        login(client, user, "wrong-password")
    assert login(client, user, PASSWORD).status_code == 423
    code = ask(client, user, outbox)

    reset(client, user, code)

    assert login(client, user, NEW_PASSWORD).status_code == 200


def test_requests_are_audited_without_the_code(
    client: TestClient, db: Session, outbox: list
) -> None:
    admin = create_user(db, Role.ADMIN)
    user = create_user(db, Role.CUSTOMER)
    code = ask(client, user, outbox)
    reset(client, user, code)

    response = client.get(
        "/api/v1/audit/logs",
        params={"user_id": str(user.id)},
        headers=auth_headers(admin),
    )

    actions = {log["action"] for log in response.json()}
    assert {"auth.password_reset_requested", "auth.password_reset"} <= actions
    assert code not in response.text
    assert NEW_PASSWORD not in response.text


def test_forgot_password_is_rate_limited(client: TestClient) -> None:
    statuses = [
        client.post(FORGOT, json={"email": f"user{i}@bank.com"}).status_code
        for i in range(6)
    ]

    assert statuses[:5] == [202] * 5
    assert statuses[5] == 429


def test_reset_attempts_are_rate_limited(client: TestClient) -> None:
    body = {"email": "nobody@bank.com", "code": "123456", "new_password": NEW_PASSWORD}

    statuses = [client.post(RESET, json=body).status_code for _ in range(11)]

    assert statuses[:10] == [400] * 10
    assert statuses[10] == 429
