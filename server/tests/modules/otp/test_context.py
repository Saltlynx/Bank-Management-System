import pytest
from sqlalchemy.orm import Session

from app.core.enums import OtpPurpose, Role
from app.core.exceptions import AppError
from app.modules.otp.service import OtpService
from tests.factories import create_user

STEP_UP = OtpPurpose.STEP_UP


def test_code_works_with_the_same_context(db: Session) -> None:
    user = create_user(db, Role.CUSTOMER)
    service = OtpService(db)
    code = service.issue(user.id, STEP_UP, context="transfer-a")

    service.verify(user.id, STEP_UP, code, context="transfer-a")


def test_code_is_refused_for_a_different_context(db: Session) -> None:
    user = create_user(db, Role.CUSTOMER)
    service = OtpService(db)
    code = service.issue(user.id, STEP_UP, context="transfer-a")

    with pytest.raises(AppError):
        service.verify(user.id, STEP_UP, code, context="transfer-b")

    service.verify(user.id, STEP_UP, code, context="transfer-a")  # still usable
