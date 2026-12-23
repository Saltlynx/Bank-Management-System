from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.enums import Role
from app.modules.users.models import User
from tests.factories import PASSWORD, auth_headers, create_user

URL = "/api/v1/auth/change-password"
NEW_PASSWORD = "Brand-new Pass9"


def body(current: str = PASSWORD, new: str = NEW_PASSWORD) -> dict[str, str]:
    return {"current_password": current, "new_password": new}


def login(client: TestClient, user: User, password: str):
    return client.post(
        "/api/v1/auth/login", json={"email": user.email, "password": password}
    )


def test_user_can_change_password_and_log_in_with_it(
    client: TestClient, db: Session
) -> None:
    user = create_user(db, Role.CUSTOMER)

    response = client.post(URL, json=body(), headers=auth_headers(user))

    assert response.status_code == 204
    assert login(client, user, NEW_PASSWORD).status_code == 200
    assert login(client, user, PASSWORD).status_code == 401


def test_wrong_current_password_returns_400(client: TestClient, db: Session) -> None:
    user = create_user(db, Role.CUSTOMER)

    response = client.post(
        URL, json=body(current="wrong-password"), headers=auth_headers(user)
    )

    assert response.status_code == 400
    assert response.json()["error"]["message"] == "Current password is incorrect"


def test_weak_new_password_returns_400(client: TestClient, db: Session) -> None:
    user = create_user(db, Role.CUSTOMER)

    response = client.post(URL, json=body(new="weak"), headers=auth_headers(user))

    assert response.status_code == 400
    assert login(client, user, PASSWORD).status_code == 200


def test_change_password_requires_a_token(client: TestClient) -> None:
    assert client.post(URL, json=body()).status_code == 401


def test_change_password_is_rate_limited(client: TestClient, db: Session) -> None:
    user = create_user(db, Role.CUSTOMER)
    headers = auth_headers(user)

    statuses = [
        client.post(
            URL, json=body(current="wrong-password"), headers=headers
        ).status_code
        for _ in range(6)
    ]
    assert statuses[:5] == [400] * 5
    assert statuses[5] == 429
