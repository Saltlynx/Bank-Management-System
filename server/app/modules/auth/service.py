import math
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any, NoReturn

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.enums import AuditAction, OtpPurpose, Role
from app.core.exceptions import (
    AccountLockedError,
    AppError,
    TooManyRequestsError,
    UnauthorizedError,
)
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
from app.modules.auth.models import LoginSession
from app.modules.auth.repository import SessionRepository
from app.modules.auth.schemas import TokenResponse
from app.modules.otp.service import INVALID_CODE_MESSAGE, OtpService
from app.modules.users.models import User
from app.modules.users.service import UserService
from app.utils.validators import password_problems

# Checked when the email doesn't exist, so response time doesn't reveal
# which emails are registered.
_DUMMY_HASH = hash_password("dummy-password-for-timing")
_INVALID_LOGIN = "Invalid email or password"
_INVALID_TOKEN = "Invalid or expired token"


class AuthService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.users = UserService(db)
        self.audit = AuditService(db)
        self.sessions = SessionRepository(db)

    # ---------- login ----------

    def login(
        self,
        email: str,
        password: str,
        *,
        ip: str | None = None,
        user_agent: str | None = None,
    ) -> TokenResponse:
        user = self.users.get_user_by_email(email)
        if user is None:
            verify_password(password, _DUMMY_HASH)
            self._reject(email, None, UnauthorizedError(_INVALID_LOGIN))

        # Lock the row, so parallel wrong guesses cannot all count as the first one.
        self.db.refresh(user, with_for_update=True)
        now = datetime.now(UTC)

        if user.locked_until is not None and user.locked_until > now:
            verify_password(password, _DUMMY_HASH)  # same timing, correct or not
            error = AccountLockedError(self._locked_message(user.locked_until, now))
            self._reject(email, user, error, {"reason": "locked"})

        password_ok = verify_password(password, user.password_hash)
        if not password_ok or not user.is_active:
            if user.is_active:
                self._count_failure(email, user, now)
            self._reject(email, user, UnauthorizedError(_INVALID_LOGIN))

        user.failed_login_count = 0
        user.locked_until = None
        if password_needs_rehash(user.password_hash):
            user.password_hash = hash_password(password)

        tokens = self._open_session(user, now, ip, user_agent)
        self.audit.record(
            AuditAction.LOGIN_SUCCESS,
            user_id=user.id,
            entity_type="user",
            entity_id=user.id,
        )
        self.db.commit()
        return tokens

    def _count_failure(self, email: str, user: User, now: datetime) -> None:
        user.failed_login_count += 1
        if user.failed_login_count < settings.MAX_FAILED_LOGINS:
            return

        user.failed_login_count = 0
        user.locked_until = now + timedelta(minutes=settings.LOCKOUT_MINUTES)
        self.audit.record(
            AuditAction.ACCOUNT_LOCKED,
            user_id=user.id,
            entity_type="user",
            entity_id=user.id,
            details={"minutes": settings.LOCKOUT_MINUTES},
        )
        error = AccountLockedError(self._locked_message(user.locked_until, now))
        self._reject(email, user, error, {"reason": "locked"})

    def _reject(
        self,
        email: str,
        user: User | None,
        error: AppError,
        extra: dict[str, Any] | None = None,
    ) -> NoReturn:
        """Record the failed attempt (it has no other effect), then reject."""
        self.audit.record(
            AuditAction.LOGIN_FAILED,
            user_id=user.id if user else None,
            entity_type="user" if user else None,
            entity_id=user.id if user else None,
            details={"email": email[:255], **(extra or {})},
        )
        self.db.commit()
        raise error

    @staticmethod
    def _locked_message(until: datetime, now: datetime) -> str:
        minutes = max(1, math.ceil((until - now).total_seconds() / 60))
        return f"Too many failed attempts. Try again in {minutes} minute(s)."

    # ---------- sessions and tokens ----------

    def _open_session(
        self, user: User, now: datetime, ip: str | None, user_agent: str | None
    ) -> TokenResponse:
        jti = uuid.uuid4().hex
        session = self.sessions.add(
            LoginSession(
                user_id=user.id,
                refresh_jti=jti,
                user_agent=(user_agent or "")[:255],
                ip_address=ip,
                last_used_at=now,
                expires_at=now + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
            )
        )
        return self._tokens(user.id, session.id, jti)

    @staticmethod
    def _tokens(user_id: uuid.UUID, session_id: uuid.UUID, jti: str) -> TokenResponse:
        subject = str(user_id)
        claims = {"sid": str(session_id)}
        return TokenResponse(
            access_token=create_access_token(subject, claims),
            refresh_token=create_refresh_token(subject, claims, jti=jti),
        )

    def refresh(self, refresh_token: str) -> TokenResponse:
        payload = decode_token(refresh_token, "refresh")
        user_id = parse_subject(payload)
        try:
            session_id = uuid.UUID(str(payload.get("sid")))
        except ValueError:
            raise UnauthorizedError(_INVALID_TOKEN) from None
        now = datetime.now(UTC)

        session = self.sessions.get(session_id, for_update=True)
        if (
            session is None
            or session.user_id != user_id
            or session.revoked_at is not None
            or session.expires_at <= now
        ):
            raise UnauthorizedError(_INVALID_TOKEN)

        if session.refresh_jti != payload.get("jti"):
            # An old refresh token was used again: it may have been stolen.
            session.revoked_at = now
            self.audit.record(
                AuditAction.REFRESH_REUSE,
                user_id=user_id,
                entity_type="user",
                entity_id=user_id,
                details={"session_id": str(session.id)},
            )
            self.db.commit()
            raise UnauthorizedError(_INVALID_TOKEN)

        user = self.users.get_active_user(user_id)
        if user is None:
            raise UnauthorizedError(_INVALID_TOKEN)

        jti = uuid.uuid4().hex
        session.refresh_jti = jti
        session.last_used_at = now
        session.expires_at = now + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
        self.db.commit()
        return self._tokens(user.id, session.id, jti)

    # ---------- logout ----------

    def logout(self, user: User, session_id: str | None) -> None:
        if session_id:
            self.sessions.revoke(uuid.UUID(session_id), datetime.now(UTC))
        self.audit.record(
            AuditAction.LOGOUT,
            user_id=user.id,
            entity_type="user",
            entity_id=user.id,
        )
        self.db.commit()

    def logout_all(self, user: User) -> None:
        self.sessions.revoke_all(user.id, datetime.now(UTC))
        self.audit.record(
            AuditAction.LOGOUT_ALL,
            user_id=user.id,
            entity_type="user",
            entity_id=user.id,
        )
        self.db.commit()

    # ---------- password ----------

    def change_password(
        self,
        user: User,
        current_password: str,
        new_password: str,
        current_session_id: str | None = None,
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
        # Every other device must log in again with the new password.
        keep = uuid.UUID(current_session_id) if current_session_id else None
        self.sessions.revoke_all(user.id, datetime.now(UTC), except_id=keep)
        self.audit.record(
            AuditAction.PASSWORD_CHANGED,
            user_id=user.id,
            entity_type="user",
            entity_id=user.id,
        )
        self.db.commit()

    # ---------- forgotten password ----------

    def request_password_reset(self, email: str) -> tuple[str, str] | None:
        """Return (email address, code) to send, or None.

        The caller answers the same way in both cases, so nobody can learn
        which emails are registered.
        """
        user = self.users.get_user_by_email(email)
        if user is None or not user.is_active:
            return None
        try:
            code = OtpService(self.db).issue(user.id, OtpPurpose.PASSWORD_RESET)
        except TooManyRequestsError:
            return None  # a code was sent a moment ago

        self.audit.record(
            AuditAction.PASSWORD_RESET_REQUESTED,
            user_id=user.id,
            entity_type="user",
            entity_id=user.id,
        )
        self.db.commit()
        return user.email, code

    def reset_password(self, email: str, code: str, new_password: str) -> None:
        # Check the password first, so a weak one does not use up the code.
        problems = password_problems(new_password, email=email)
        if problems:
            raise AppError("; ".join(problems))

        user = self.users.get_user_by_email(email)
        if user is None or not user.is_active:
            raise AppError(INVALID_CODE_MESSAGE)
        OtpService(self.db).verify(user.id, OtpPurpose.PASSWORD_RESET, code)

        user.password_hash = hash_password(new_password)
        user.failed_login_count = 0
        user.locked_until = None  # the owner proved they control the email
        self.sessions.revoke_all(user.id, datetime.now(UTC))
        self.audit.record(
            AuditAction.PASSWORD_RESET,
            user_id=user.id,
            entity_type="user",
            entity_id=user.id,
        )
        self.db.commit()

    # ---------- account activation ----------

    def activate_account(self, email: str, code: str, password: str) -> None:
        # Check the password first, so a weak one does not use up the code.
        problems = password_problems(password, email=email)
        if problems:
            raise AppError("; ".join(problems))

        user = self.users.get_user_by_email(email)
        # Same error for every case, so nobody can learn which logins exist.
        if user is None or user.is_active or user.role != Role.CUSTOMER:
            raise AppError(INVALID_CODE_MESSAGE)
        OtpService(self.db).verify(user.id, OtpPurpose.ACTIVATION, code)

        user.password_hash = hash_password(password)
        user.is_active = True
        user.failed_login_count = 0
        user.locked_until = None
        self.audit.record(
            AuditAction.ACCOUNT_ACTIVATED,
            user_id=user.id,
            entity_type="user",
            entity_id=user.id,
        )
        self.db.commit()
