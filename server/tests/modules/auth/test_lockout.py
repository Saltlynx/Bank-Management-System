from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.enums import Role
from app.core.exceptions import AccountLockedError, UnauthorizedError
from app.modules.audit.service import AuditService
from app.modules.auth.service import AuthService
from app.modules.users.models import User
from app.modules.users.service import UserService
from tests.factories import PASSWORD, create_user

LIMIT = settings.MAX_FAILED_LOGINS


def fail(db: Session, user: User, times: int) -> None:
    for _ in range(times):
        with pytest.raises(UnauthorizedError):
            AuthService(db).login(user.email, "wrong-password")


def lock(db: Session, user: User) -> None:
    fail(db, user, LIMIT - 1)
    with pytest.raises(AccountLockedError):
        AuthService(db).login(user.email, "wrong-password")


def test_failures_below_the_limit_do_not_lock(db: Session) -> None:
    user = create_user(db, Role.TELLER)

    fail(db, user, LIMIT - 1)

    assert AuthService(db).login(user.email, PASSWORD).access_token


def test_the_last_allowed_failure_locks_the_account(db: Session) -> None:
    user = create_user(db, Role.TELLER)

    lock(db, user)

    assert user.locked_until is not None
    assert user.locked_until > datetime.now(UTC)


def test_correct_password_is_refused_while_locked(db: Session) -> None:
    user = create_user(db, Role.TELLER)
    lock(db, user)

    with pytest.raises(AccountLockedError):
        AuthService(db).login(user.email, PASSWORD)


def test_lock_ends_after_the_time_passes(db: Session) -> None:
    user = create_user(db, Role.TELLER)
    lock(db, user)
    user.locked_until = datetime.now(UTC) - timedelta(seconds=1)
    db.flush()

    AuthService(db).login(user.email, PASSWORD)

    assert user.locked_until is None


def test_successful_login_resets_the_counter(db: Session) -> None:
    user = create_user(db, Role.TELLER)
    fail(db, user, LIMIT - 2)

    AuthService(db).login(user.email, PASSWORD)
    assert user.failed_login_count == 0

    fail(db, user, LIMIT - 1)  # would have locked without the reset


def test_locking_is_audited(db: Session) -> None:
    user = create_user(db, Role.TELLER)

    lock(db, user)

    logs = AuditService(db).list_logs(user_id=user.id, action="auth.account_locked")
    assert len(logs) == 1


def test_admin_can_unlock(db: Session) -> None:
    user = create_user(db, Role.TELLER)
    admin = create_user(db, Role.ADMIN)
    lock(db, user)

    UserService(db).unlock_user(user.id, admin)

    assert AuthService(db).login(user.email, PASSWORD).access_token


def test_unknown_emails_are_never_locked(db: Session) -> None:
    for _ in range(LIMIT + 3):
        with pytest.raises(UnauthorizedError):
            AuthService(db).login("nobody@bank.com", "wrong-password")
