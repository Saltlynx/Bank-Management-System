from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token, create_refresh_token
from app.modules.users.models import User
from app.modules.users.schemas import UserCreate
from app.modules.users.service import UserService

PASSWORD = "Secret123!"
EMAIL = "ana@bank.com"


def create_user(db: Session) -> User:
    data = UserCreate(email=EMAIL, full_name="Ana Bekele", password=PASSWORD)
    return UserService(db).create_user(data)


def login(client: TestClient, email: str = EMAIL, password: str = PASSWORD):
    return client.post(
        "/api/v1/auth/login", json={"email": email, "password": password}
    )


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_login_returns_both_tokens(client: TestClient, db: Session) -> None:
    create_user(db)

    response = login(client)

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["refresh_token"]


def test_wrong_password_is_rejected(client: TestClient, db: Session) -> None:
    create_user(db)

    response = login(client, password="wrong-password")

    assert response.status_code == 401
    assert response.json()["error"]["message"] == "Invalid email or password"


def test_unknown_email_gives_the_same_error(client: TestClient) -> None:
    response = login(client, email="nobody@bank.com")

    assert response.status_code == 401
    assert response.json()["error"]["message"] == "Invalid email or password"


def test_inactive_user_cannot_log_in(client: TestClient, db: Session) -> None:
    user = create_user(db)
    user.is_active = False
    db.commit()

    response = login(client)

    assert response.status_code == 401


def test_me_returns_current_user_without_password(
    client: TestClient, db: Session
) -> None:
    user = create_user(db)
    token = create_access_token(str(user.id))

    response = client.get("/api/v1/auth/me", headers=bearer(token))

    assert response.status_code == 200
    assert response.json()["email"] == EMAIL
    assert "password_hash" not in response.json()


def test_me_without_token_is_rejected(client: TestClient) -> None:
    response = client.get("/api/v1/auth/me")

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"


def test_refresh_token_cannot_access_protected_routes(
    client: TestClient, db: Session
) -> None:
    user = create_user(db)
    token = create_refresh_token(str(user.id))

    response = client.get("/api/v1/auth/me", headers=bearer(token))

    assert response.status_code == 401


def test_refresh_returns_new_tokens(client: TestClient, db: Session) -> None:
    create_user(db)
    refresh_token = login(client).json()["refresh_token"]

    response = client.post(
        "/api/v1/auth/refresh", json={"refresh_token": refresh_token}
    )

    assert response.status_code == 200
    assert response.json()["access_token"]


def test_access_token_cannot_be_used_to_refresh(
    client: TestClient, db: Session
) -> None:
    user = create_user(db)
    access_token = create_access_token(str(user.id))

    response = client.post("/api/v1/auth/refresh", json={"refresh_token": access_token})

    assert response.status_code == 401
