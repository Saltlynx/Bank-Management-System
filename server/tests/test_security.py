from datetime import UTC, datetime, timedelta

import jwt
import pytest

from app.core.config import settings
from app.core.exceptions import UnauthorizedError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    password_needs_rehash,
    verify_password,
)


def test_hash_is_argon2_and_not_plain_text() -> None:
    password_hash = hash_password("Secret123!")

    assert password_hash.startswith("$argon2")
    assert "Secret123!" not in password_hash


def test_same_password_gives_different_hashes() -> None:
    assert hash_password("Secret123!") != hash_password("Secret123!")


def test_verify_password_accepts_correct_and_rejects_wrong() -> None:
    password_hash = hash_password("Secret123!")

    assert verify_password("Secret123!", password_hash) is True
    assert verify_password("wrong", password_hash) is False


def test_verify_password_rejects_garbage_hash() -> None:
    assert verify_password("Secret123!", "not-a-real-hash") is False


def test_fresh_hash_does_not_need_rehash() -> None:
    assert password_needs_rehash(hash_password("Secret123!")) is False


def test_access_token_round_trip_keeps_claims() -> None:
    token = create_access_token("42", {"role": "admin"})

    payload = decode_token(token, "access")

    assert payload["sub"] == "42"
    assert payload["role"] == "admin"
    assert payload["type"] == "access"


def test_refresh_token_cannot_be_used_as_access_token() -> None:
    token = create_refresh_token("42")

    with pytest.raises(UnauthorizedError):
        decode_token(token, "access")


def test_access_token_cannot_be_used_as_refresh_token() -> None:
    token = create_access_token("42")

    with pytest.raises(UnauthorizedError):
        decode_token(token, "refresh")


def test_expired_token_is_rejected() -> None:
    expired = jwt.encode(
        {
            "sub": "42",
            "type": "access",
            "exp": datetime.now(UTC) - timedelta(minutes=1),
        },
        settings.SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )

    with pytest.raises(UnauthorizedError):
        decode_token(expired, "access")


def test_token_signed_with_wrong_key_is_rejected() -> None:
    forged = jwt.encode(
        {
            "sub": "42",
            "type": "access",
            "exp": datetime.now(UTC) + timedelta(minutes=5),
        },
        "a-completely-different-secret-key-1234567890",
        algorithm="HS256",
    )

    with pytest.raises(UnauthorizedError):
        decode_token(forged, "access")


def test_garbage_token_is_rejected() -> None:
    with pytest.raises(UnauthorizedError):
        decode_token("this.is.not-a-token", "access")
