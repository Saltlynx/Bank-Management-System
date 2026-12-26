import hashlib
import hmac
import secrets
import string
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.enums import OtpPurpose
from app.core.exceptions import AppError, TooManyRequestsError
from app.modules.otp.models import OtpCode
from app.modules.otp.repository import OtpRepository

INVALID_CODE_MESSAGE = "Invalid or expired code"


def _hash(user_id: uuid.UUID, purpose: OtpPurpose, code: str, context: str) -> str:
    # Keyed with the secret key and bound to the user, the purpose and the context.
    message = f"{user_id}:{purpose.value}:{context}:{code}".encode()
    return hmac.new(settings.SECRET_KEY.encode(), message, hashlib.sha256).hexdigest()


class OtpService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = OtpRepository(db)

    def issue(self, user_id: uuid.UUID, purpose: OtpPurpose, context: str = "") -> str:
        """Create a code and return it so the caller can send it. Does NOT commit."""
        now = datetime.now(UTC)
        latest = self.repo.latest(user_id, purpose.value)
        if latest is not None:
            age = (now - latest.created_at).total_seconds()
            if age < settings.OTP_RESEND_SECONDS:
                raise TooManyRequestsError("Please wait a moment before asking again")

        self.repo.cancel_active(user_id, purpose.value, now)
        code = "".join(
            secrets.choice(string.digits) for _ in range(settings.OTP_LENGTH)
        )
        self.repo.add(
            OtpCode(
                user_id=user_id,
                purpose=purpose.value,
                code_hash=_hash(user_id, purpose, code, context),
                expires_at=now + timedelta(minutes=settings.OTP_TTL_MINUTES),
            )
        )
        return code

    def verify(
        self, user_id: uuid.UUID, purpose: OtpPurpose, code: str, context: str = ""
    ) -> None:
        """Check a code. On success it is marked used, WITHOUT committing, so the
        caller's own change and the code's use are saved together.

        A wrong guess is saved (committed) before the error is raised.
        """
        now = datetime.now(UTC)
        otp = self.repo.latest(user_id, purpose.value, for_update=True)
        if (
            otp is None
            or otp.consumed_at is not None
            or otp.expires_at <= now
            or otp.attempts >= settings.OTP_MAX_ATTEMPTS
        ):
            raise AppError(INVALID_CODE_MESSAGE)

        expected = otp.code_hash
        actual = _hash(user_id, purpose, code.strip(), context)
        if not hmac.compare_digest(expected, actual):
            otp.attempts += 1
            self.db.commit()
            raise AppError(INVALID_CODE_MESSAGE)

        otp.consumed_at = now
        self.db.flush()
