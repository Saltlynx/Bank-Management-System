from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.enums import OtpPurpose, Role
from app.core.exceptions import AppError, TooManyRequestsError
from app.modules.otp.service import OtpService
from tests.factories import create_user

RESET = OtpPurpose.PASSWORD_RESET


def wrong_code(code: str) -> str:
    return "000000" if code != "000000" else "111111"


def make_old(service: OtpService, user_id, purpose: OtpPurpose = RESET) -> None:
    """Pretend the last code was issued two minutes ago (past the cooldown)."""
    otp = service.repo.latest(user_id, purpose.value)
    otp.created_at = datetime.now(UTC) - timedelta(minutes=2)
    service.db.flush()


def test_issue_returns_a_numeric_code_and_stores_only_a_hash(db: Session) -> None:
    user = create_user(db, Role.CUSTOMER)
    service = OtpService(db)

    code = service.issue(user.id, RESET)

    assert len(code) == settings.OTP_LENGTH
    assert code.isdigit()
    stored = service.repo.latest(user.id, RESET.value)
    assert stored.code_hash != code
    assert code not in stored.code_hash


def test_correct_code_is_accepted_once(db: Session) -> None:
    user = create_user(db, Role.CUSTOMER)
    service = OtpService(db)
    code = service.issue(user.id, RESET)

    service.verify(user.id, RESET, code)

    with pytest.raises(AppError):
        service.verify(user.id, RESET, code)


def test_surrounding_spaces_are_ignored(db: Session) -> None:
    user = create_user(db, Role.CUSTOMER)
    service = OtpService(db)
    code = service.issue(user.id, RESET)

    service.verify(user.id, RESET, f"  {code} ")


def test_wrong_code_is_rejected_and_counted(db: Session) -> None:
    user = create_user(db, Role.CUSTOMER)
    service = OtpService(db)
    code = service.issue(user.id, RESET)

    with pytest.raises(AppError):
        service.verify(user.id, RESET, wrong_code(code))

    assert service.repo.latest(user.id, RESET.value).attempts == 1
    service.verify(user.id, RESET, code)  # the right one still works


def test_too_many_wrong_guesses_lock_the_code(db: Session) -> None:
    user = create_user(db, Role.CUSTOMER)
    service = OtpService(db)
    code = service.issue(user.id, RESET)

    for _ in range(settings.OTP_MAX_ATTEMPTS):
        with pytest.raises(AppError):
            service.verify(user.id, RESET, wrong_code(code))

    with pytest.raises(AppError):
        service.verify(user.id, RESET, code)  # even the right code is dead now


def test_expired_code_is_rejected(db: Session) -> None:
    user = create_user(db, Role.CUSTOMER)
    service = OtpService(db)
    code = service.issue(user.id, RESET)
    service.repo.latest(user.id, RESET.value).expires_at = datetime.now(
        UTC
    ) - timedelta(seconds=1)
    db.flush()

    with pytest.raises(AppError):
        service.verify(user.id, RESET, code)


def test_asking_again_too_soon_is_refused(db: Session) -> None:
    user = create_user(db, Role.CUSTOMER)
    service = OtpService(db)
    service.issue(user.id, RESET)

    with pytest.raises(TooManyRequestsError):
        service.issue(user.id, RESET)


def test_a_new_code_cancels_the_old_one(db: Session) -> None:
    user = create_user(db, Role.CUSTOMER)
    service = OtpService(db)
    first = service.issue(user.id, RESET)
    make_old(service, user.id)

    second = service.issue(user.id, RESET)

    with pytest.raises(AppError):
        service.verify(user.id, RESET, first)
    service.verify(user.id, RESET, second)


def test_a_code_only_works_for_its_own_purpose(db: Session) -> None:
    user = create_user(db, Role.CUSTOMER)
    service = OtpService(db)
    code = service.issue(user.id, RESET)

    with pytest.raises(AppError):
        service.verify(user.id, OtpPurpose.STEP_UP, code)


def test_a_code_only_works_for_its_own_user(db: Session) -> None:
    owner = create_user(db, Role.CUSTOMER)
    stranger = create_user(db, Role.TELLER)
    service = OtpService(db)
    code = service.issue(owner.id, RESET)

    with pytest.raises(AppError):
        service.verify(stranger.id, RESET, code)
