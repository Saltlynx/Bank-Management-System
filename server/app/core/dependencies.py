import uuid
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Annotated, Any

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.enums import Role
from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.permissions import Permission, has_permission
from app.core.security import decode_token, parse_subject
from app.modules.auth.repository import SessionRepository
from app.modules.users.models import User
from app.modules.users.service import UserService

DbSession = Annotated[Session, Depends(get_db)]

# auto_error=False so a missing token goes through our own JSON error format.
bearer_scheme = HTTPBearer(auto_error=False)

_INVALID = "Invalid or expired token"


def get_access_payload(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> dict[str, Any]:
    if credentials is None:
        raise UnauthorizedError()
    return decode_token(credentials.credentials, "access")


AccessPayload = Annotated[dict[str, Any], Depends(get_access_payload)]


def get_current_user(payload: AccessPayload, db: DbSession) -> User:
    user = UserService(db).get_active_user(parse_subject(payload))
    if user is None:
        raise UnauthorizedError(_INVALID)

    # Tokens made by login always carry a session ID. Tokens without one can only
    # be made by code holding the secret key (our tests). Step 77 will require it.
    session_id = payload.get("sid")
    if session_id is not None:
        try:
            sid = uuid.UUID(str(session_id))
        except ValueError:
            raise UnauthorizedError(_INVALID) from None
        if not SessionRepository(db).is_active(sid, datetime.now(UTC)):
            raise UnauthorizedError(_INVALID)
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_role(*roles: Role) -> Callable[[User], User]:
    """Allow the request only if the current user has one of the given roles."""

    def checker(user: CurrentUser) -> User:
        if user.role not in roles:
            raise ForbiddenError()
        return user

    return checker


def require_permission(permission: Permission) -> Callable[[User], User]:
    """Allow the request only if the user's role has the given permission."""

    def checker(user: CurrentUser) -> User:
        if not has_permission(user.role, permission):
            raise ForbiddenError()
        return user

    return checker
