import uuid

import pytest
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.core.enums import Role
from app.core.exceptions import ConflictError, NotFoundError
from app.core.security import verify_password
from app.modules.users.schemas import UserCreate, UserRead
from app.modules.users.service import UserService


def make_user_data(**overrides: object) -> UserCreate:
    values: dict[str, object] = {
        "email": "ana@bank.com",
        "full_name": "Ana Bekele",
        "password": "Secret123!",
    }
    values.update(overrides)
    return UserCreate(**values)  # type: ignore[arg-type]


def test_create_user_hashes_password_and_defaults_to_customer(db: Session) -> None:
    user = UserService(db).create_user(make_user_data())

    assert user.id is not None
    assert user.role == Role.CUSTOMER
    assert user.is_active is True
    assert user.password_hash != "Secret123!"
    assert verify_password("Secret123!", user.password_hash)


def test_create_user_lowercases_email(db: Session) -> None:
    user = UserService(db).create_user(make_user_data(email="Ana@Bank.COM"))

    assert user.email == "ana@bank.com"


def test_duplicate_email_is_rejected(db: Session) -> None:
    service = UserService(db)
    service.create_user(make_user_data())

    with pytest.raises(ConflictError):
        service.create_user(make_user_data())


def test_duplicate_email_is_rejected_ignoring_case(db: Session) -> None:
    service = UserService(db)
    service.create_user(make_user_data())

    with pytest.raises(ConflictError):
        service.create_user(make_user_data(email="ANA@bank.com"))


def test_get_user_returns_the_user(db: Session) -> None:
    service = UserService(db)
    created = service.create_user(make_user_data())

    assert service.get_user(created.id).email == "ana@bank.com"


def test_get_user_raises_when_missing(db: Session) -> None:
    with pytest.raises(NotFoundError):
        UserService(db).get_user(uuid.uuid4())


def test_get_user_by_email_returns_none_when_missing(db: Session) -> None:
    assert UserService(db).get_user_by_email("nobody@bank.com") is None


def test_short_password_is_rejected_by_schema() -> None:
    with pytest.raises(ValidationError):
        make_user_data(password="short")


def test_invalid_email_is_rejected_by_schema() -> None:
    with pytest.raises(ValidationError):
        make_user_data(email="not-an-email")


def test_user_read_never_exposes_password_hash(db: Session) -> None:
    user = UserService(db).create_user(make_user_data())

    data = UserRead.model_validate(user).model_dump()

    assert "password_hash" not in data
    assert "password" not in data


def test_weak_password_is_rejected_by_schema() -> None:
    with pytest.raises(ValidationError):
        make_user_data(password="alllowercase")
