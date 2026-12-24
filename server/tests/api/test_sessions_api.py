from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.enums import Role
from app.modules.users.models import User
from tests.factories import PASSWORD, auth_headers, create_user

LOGIN = "/api/v1/auth/login"


def login(client: TestClient, user: User, password: str = PASSWORD):
    return client.post(LOGIN, json={"email": user.email, "password": password})


def bearer(tokens: dict[str, str]) -> dict[str, str]:
    return {"Authorization": f"Bearer {tokens['access_token']}"}


def test_logout_makes_the_access_token_useless(client: TestClient, db: Session) -> None:
    user = create_user(db, Role.CUSTOMER)
    tokens = login(client, user).json()
    assert client.get("/api/v1/auth/me", headers=bearer(tokens)).status_code == 200

    response = client.post("/api/v1/auth/logout", headers=bearer(tokens))

    assert response.status_code == 204
    assert client.get("/api/v1/auth/me", headers=bearer(tokens)).status_code == 401


def test_refresh_fails_after_logout(client: TestClient, db: Session) -> None:
    user = create_user(db, Role.CUSTOMER)
    tokens = login(client, user).json()
    client.post("/api/v1/auth/logout", headers=bearer(tokens))

    response = client.post(
        "/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]}
    )

    assert response.status_code == 401


def test_logout_all_ends_the_other_device_too(client: TestClient, db: Session) -> None:
    user = create_user(db, Role.CUSTOMER)
    laptop = login(client, user).json()
    phone = login(client, user).json()

    client.post("/api/v1/auth/logout-all", headers=bearer(laptop))

    assert client.get("/api/v1/auth/me", headers=bearer(phone)).status_code == 401


def test_password_change_signs_out_the_other_device(
    client: TestClient, db: Session
) -> None:
    user = create_user(db, Role.CUSTOMER)
    laptop = login(client, user).json()
    phone = login(client, user).json()

    response = client.post(
        "/api/v1/auth/change-password",
        json={"current_password": PASSWORD, "new_password": "Brand-new Pass9"},
        headers=bearer(phone),
    )

    assert response.status_code == 204
    assert client.get("/api/v1/auth/me", headers=bearer(laptop)).status_code == 401
    assert client.get("/api/v1/auth/me", headers=bearer(phone)).status_code == 200


def test_five_wrong_passwords_lock_the_account(client: TestClient, db: Session) -> None:
    user = create_user(db, Role.CUSTOMER)

    statuses = [login(client, user, "wrong-password").status_code for _ in range(5)]

    assert statuses == [401, 401, 401, 401, 423]
    locked = login(client, user)  # the right password is refused too
    assert locked.status_code == 423
    assert locked.json()["error"]["code"] == "account_locked"
    assert "minute" in locked.json()["error"]["message"]


def test_admin_can_unlock_an_account(client: TestClient, db: Session) -> None:
    admin = create_user(db, Role.ADMIN)
    user = create_user(db, Role.CUSTOMER)
    for _ in range(5):
        login(client, user, "wrong-password")

    response = client.post(
        f"/api/v1/users/{user.id}/unlock", headers=auth_headers(admin)
    )

    assert response.status_code == 200
    assert login(client, user).status_code == 200


def test_customer_cannot_unlock_accounts(client: TestClient, db: Session) -> None:
    customer = create_user(db, Role.CUSTOMER)
    other = create_user(db, Role.TELLER)

    response = client.post(
        f"/api/v1/users/{other.id}/unlock", headers=auth_headers(customer)
    )

    assert response.status_code == 403
