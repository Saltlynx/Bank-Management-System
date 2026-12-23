from typing import NoReturn

from sqlalchemy.orm import Session

from app.core.enums import AuditAction
from app.core.exceptions import AppError, UnauthorizedError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    parse_subject,
    password_needs_rehash,
    verify_password,
)
from app.modules.audit.service import AuditService
from app.modules.auth.schemas import TokenResponse
from app.modules.users.models import User
from app.modules.users.service import UserService
from app.utils.validators import password_problems

# Checked when the email doesn't exist, so response time doesn't reveal
# which emails are registered.
_DUMMY_HASH = hash_password("dummy-password-for-timing")
_INVALID_LOGIN = "Invalid email or password"


class AuthService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.users = UserService(db)
        self.audit = AuditService(db)

    def login(self, email: str, password: str) -> TokenResponse:
        user = self.users.get_user_by_email(email)

        if user is None:
            verify_password(password, _DUMMY_HASH)
            self._fail_login(email)

        if not verify_password(password, user.password_hash) or not user.is_active:
            self._fail_login(email, user)

        if password_needs_rehash(user.password_hash):
            user.password_hash = hash_password(password)

        self.audit.record(
            AuditAction.LOGIN_SUCCESS,
            user_id=user.id,
            entity_type="user",
            entity_id=user.id,
        )
        self.db.commit()
        return self._issue_tokens(user)

    def refresh(self, refresh_token: str) -> TokenResponse:
        payload = decode_token(refresh_token, "refresh")
        user = self.users.get_active_user(parse_subject(payload))
        if user is None:
            raise UnauthorizedError("Invalid or expired token")
        return self._issue_tokens(user)

    def change_password(
        self, user: User, current_password: str, new_password: str
    ) -> None:
        # A plain 400, not 401: the frontend treats 401 as "token expired".
        if not verify_password(current_password, user.password_hash):
            raise AppError("Current password is incorrect")
        if new_password == current_password:
            raise AppError("The new password must be different from the current one")

        problems = password_problems(new_password, email=user.email)
        if problems:
            raise AppError("; ".join(problems))

        user.password_hash = hash_password(new_password)
        self.audit.record(
            AuditAction.PASSWORD_CHANGED,
            user_id=user.id,
            entity_type="user",
            entity_id=user.id,
        )
        self.db.commit()

    def _fail_login(self, email: str, user: User | None = None) -> NoReturn:
        """Record the failed attempt (it has no other effect), then reject."""
        self.audit.record(
            AuditAction.LOGIN_FAILED,
            user_id=user.id if user else None,
            entity_type="user" if user else None,
            entity_id=user.id if user else None,
            details={"email": email[:255]},
        )
        self.db.commit()
        raise UnauthorizedError(_INVALID_LOGIN)

    @staticmethod
    def _issue_tokens(user: User) -> TokenResponse:
        subject = str(user.id)
        return TokenResponse(
            access_token=create_access_token(subject),
            refresh_token=create_refresh_token(subject),
        )
