import uuid
from datetime import UTC, datetime, timedelta
from typing import Any, Literal

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from app.core.config import settings
from app.core.exceptions import UnauthorizedError

TokenType = Literal["access", "refresh"]

_hasher = PasswordHasher()


# ---------- Passwords ----------


def hash_password(password: str) -> str:
    """Return a salted Argon2 hash of the password."""
    return _hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    """Check a password against a stored hash. Never raises on a bad password."""
    try:
        return _hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


def password_needs_rehash(password_hash: str) -> bool:
    """True if the hash was made with outdated Argon2 settings."""
    return _hasher.check_needs_rehash(password_hash)


# ---------- JWT tokens ----------


def _create_token(
    subject: str,
    token_type: TokenType,
    expires_delta: timedelta,
    extra_claims: dict[str, Any] | None = None,
    jti: str | None = None,
) -> str:
    now = datetime.now(UTC)

    payload: dict[str, Any] = {
        **(extra_claims or {}),
        "sub": subject,
        "type": token_type,
        "jti": jti or uuid.uuid4().hex,
        "iat": now,
        "exp": now + expires_delta,
    }

    return jwt.encode(
        payload,
        settings.SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )


def create_access_token(
    subject: str,
    extra_claims: dict[str, Any] | None = None,
) -> str:
    """Create a short-lived access token."""
    return _create_token(
        subject,
        "access",
        timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
        extra_claims,
    )


def create_refresh_token(
    subject: str,
    extra_claims: dict[str, Any] | None = None,
    jti: str | None = None,
) -> str:
    """Create a long-lived refresh token."""
    return _create_token(
        subject,
        "refresh",
        timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        extra_claims,
        jti,
    )


def decode_token(token: str, expected_type: TokenType) -> dict[str, Any]:
    """Validate a token and return its payload, or raise UnauthorizedError."""
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
            options={"require": ["exp", "sub", "type"]},
        )
    except jwt.InvalidTokenError:
        raise UnauthorizedError("Invalid or expired token") from None

    if payload["type"] != expected_type:
        raise UnauthorizedError("Invalid token type")

    return payload


def parse_subject(payload: dict[str, Any]) -> uuid.UUID:
    """Read the user ID from a decoded token, or raise UnauthorizedError."""
    try:
        return uuid.UUID(payload["sub"])
    except (ValueError, TypeError):
        raise UnauthorizedError("Invalid or expired token") from None
