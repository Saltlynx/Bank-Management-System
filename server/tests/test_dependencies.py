from collections.abc import Generator
from typing import Annotated

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import require_role
from app.core.enums import Role
from app.core.exceptions import register_exception_handlers
from app.core.security import create_access_token
from app.modules.users.models import User
from app.modules.users.schemas import UserCreate
from app.modules.users.service import UserService


@pytest.fixture
def role_client(db: Session) -> Generator[TestClient, None, None]:
    app = FastAPI()
    register_exception_handlers(app)

    @app.get("/admin-only")
    def admin_only(
        user: Annotated[User, Depends(require_role(Role.ADMIN))],
    ) -> dict[str, str]:
        return {"email": user.email}

    app.dependency_overrides[get_db] = lambda: db
    with TestClient(app) as test_client:
        yield test_client


def make_user(db: Session, role: Role) -> User:
    data = UserCreate(
        email=f"{role.value}@bank.com",
        full_name="Test User",
        password="Secret123!",
        role=role,
    )
    return UserService(db).create_user(data)


def auth(user: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_access_token(str(user.id))}"}


def test_no_token_gives_401(role_client: TestClient) -> None:
    assert role_client.get("/admin-only").status_code == 401


def test_wrong_role_gives_403(role_client: TestClient, db: Session) -> None:
    customer = make_user(db, Role.CUSTOMER)

    response = role_client.get("/admin-only", headers=auth(customer))

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "forbidden"


def test_allowed_role_gives_200(role_client: TestClient, db: Session) -> None:
    admin = make_user(db, Role.ADMIN)

    response = role_client.get("/admin-only", headers=auth(admin))

    assert response.status_code == 200
    assert response.json() == {"email": "admin@bank.com"}
