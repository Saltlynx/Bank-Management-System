from sqlalchemy.orm import Session

from app.core.exceptions import UnauthorizedError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    parse_subject,
    password_needs_rehash,
    verify_password,
)
from app.modules.auth.schemas import TokenResponse
from app.modules.users.models import User
from app.modules.users.service import UserService

# Checked when the email doesn't exist, so response time doesn't reveal
# which emails are registered.
_DUMMY_HASH = hash_password("dummy-password-for-timing")
_INVALID_LOGIN = "Invalid email or password"


class AuthService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.users = UserService(db)

    def login(self, email: str, password: str) -> TokenResponse:
        user = self.users.get_user_by_email(email)

        if user is None:
            verify_password(password, _DUMMY_HASH)
            raise UnauthorizedError(_INVALID_LOGIN)

        if not verify_password(password, user.password_hash) or not user.is_active:
            raise UnauthorizedError(_INVALID_LOGIN)

        if password_needs_rehash(user.password_hash):
            user.password_hash = hash_password(password)
            self.db.commit()

        return self._issue_tokens(user)

    def refresh(self, refresh_token: str) -> TokenResponse:
        payload = decode_token(refresh_token, "refresh")
        user = self.users.get_active_user(parse_subject(payload))
        if user is None:
            raise UnauthorizedError("Invalid or expired token")
        return self._issue_tokens(user)

    @staticmethod
    def _issue_tokens(user: User) -> TokenResponse:
        subject = str(user.id)
        return TokenResponse(
            access_token=create_access_token(subject),
            refresh_token=create_refresh_token(subject),
        )
