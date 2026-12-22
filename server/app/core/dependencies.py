from collections.abc import Callable
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.enums import Role
from app.core.exceptions import ForbiddenError, UnauthorizedError
from app.core.permissions import Permission, has_permission
from app.core.security import decode_token, parse_subject
from app.modules.users.models import User
from app.modules.users.service import UserService

DbSession = Annotated[Session, Depends(get_db)]

# auto_error=False so a missing token goes through our own JSON error format.
bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: DbSession,
) -> User:
    if credentials is None:
        raise UnauthorizedError()

    payload = decode_token(credentials.credentials, "access")
    user = UserService(db).get_active_user(parse_subject(payload))
    if user is None:
        raise UnauthorizedError("Invalid or expired token")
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
