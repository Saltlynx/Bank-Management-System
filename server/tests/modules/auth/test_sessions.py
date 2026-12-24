import uuid
from datetime import UTC, datetime

import pytest
from sqlalchemy.orm import Session

from app.core.enums import Role
from app.core.exceptions import UnauthorizedError
from app.core.security import create_refresh_token, decode_token
from app.modules.auth.repository import SessionRepository
from app.modules.auth.service import AuthService
from tests.factories import PASSWORD, create_user


def session_id(access_token: str) -> uuid.UUID:
    return uuid.UUID(decode_token(access_token, "access")["sid"])


def active(db: Session, sid: uuid.UUID) -> bool:
    return SessionRepository(db).is_active(sid, datetime.now(UTC))


def test_login_opens_an_active_session(db: Session) -> None:
    user = create_user(db, Role.TELLER)

    tokens = AuthService(db).login(user.email, PASSWORD, ip="10.0.0.5")

    assert active(db, session_id(tokens.access_token))


def test_refresh_rotates_the_refresh_token(db: Session) -> None:
    user = create_user(db, Role.TELLER)
    service = AuthService(db)
    first = service.login(user.email, PASSWORD)

    second = service.refresh(first.refresh_token)

    assert second.refresh_token != first.refresh_token
    assert session_id(second.access_token) == session_id(first.access_token)


def test_reusing_an_old_refresh_token_kills_the_session(db: Session) -> None:
    user = create_user(db, Role.TELLER)
    service = AuthService(db)
    first = service.login(user.email, PASSWORD)
    second = service.refresh(first.refresh_token)

    with pytest.raises(UnauthorizedError):
        service.refresh(first.refresh_token)  # the old one again

    assert not active(db, session_id(second.access_token))
    with pytest.raises(UnauthorizedError):
        service.refresh(second.refresh_token)  # even the newest one is dead now


def test_refresh_token_without_a_session_is_rejected(db: Session) -> None:
    user = create_user(db, Role.TELLER)

    with pytest.raises(UnauthorizedError):
        AuthService(db).refresh(create_refresh_token(str(user.id)))


def test_logout_ends_only_that_session(db: Session) -> None:
    user = create_user(db, Role.TELLER)
    service = AuthService(db)
    first = service.login(user.email, PASSWORD)
    other = service.login(user.email, PASSWORD)

    service.logout(user, str(session_id(first.access_token)))

    assert not active(db, session_id(first.access_token))
    assert active(db, session_id(other.access_token))


def test_logout_all_ends_every_session(db: Session) -> None:
    user = create_user(db, Role.TELLER)
    service = AuthService(db)
    first = service.login(user.email, PASSWORD)
    other = service.login(user.email, PASSWORD)

    service.logout_all(user)

    assert not active(db, session_id(first.access_token))
    assert not active(db, session_id(other.access_token))


def test_password_change_ends_other_sessions_but_keeps_this_one(db: Session) -> None:
    user = create_user(db, Role.TELLER)
    service = AuthService(db)
    mine = service.login(user.email, PASSWORD)
    other = service.login(user.email, PASSWORD)

    service.change_password(
        user, PASSWORD, "Brand-new Pass9", str(session_id(mine.access_token))
    )

    assert active(db, session_id(mine.access_token))
    assert not active(db, session_id(other.access_token))
