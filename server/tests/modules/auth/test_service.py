import pytest
from sqlalchemy.orm import Session

from app.core.enums import Role
from app.core.exceptions import AppError
from app.core.security import verify_password
from app.modules.audit.service import AuditService
from app.modules.auth.service import AuthService
from tests.factories import PASSWORD, create_user

NEW_PASSWORD = "Brand-new Pass9"


def test_change_password_replaces_the_hash(db: Session) -> None:
    user = create_user(db, Role.TELLER)

    AuthService(db).change_password(user, PASSWORD, NEW_PASSWORD)

    assert verify_password(NEW_PASSWORD, user.password_hash)
    assert not verify_password(PASSWORD, user.password_hash)


def test_wrong_current_password_is_rejected(db: Session) -> None:
    user = create_user(db, Role.TELLER)

    with pytest.raises(AppError, match="Current password is incorrect"):
        AuthService(db).change_password(user, "wrong-password", NEW_PASSWORD)

    assert verify_password(PASSWORD, user.password_hash)


def test_weak_new_password_is_rejected(db: Session) -> None:
    user = create_user(db, Role.TELLER)

    with pytest.raises(AppError):
        AuthService(db).change_password(user, PASSWORD, "weak")

    assert verify_password(PASSWORD, user.password_hash)


def test_new_password_must_differ(db: Session) -> None:
    user = create_user(db, Role.TELLER)

    with pytest.raises(AppError, match="different"):
        AuthService(db).change_password(user, PASSWORD, PASSWORD)


def test_password_change_is_audited_without_the_password(db: Session) -> None:
    user = create_user(db, Role.TELLER)

    AuthService(db).change_password(user, PASSWORD, NEW_PASSWORD)

    logs = AuditService(db).list_logs(user_id=user.id, action="auth.password_changed")
    assert len(logs) == 1
    assert NEW_PASSWORD not in str(logs[0].details)
