import uuid
from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.modules.otp.models import OtpCode


class OtpRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def add(self, otp: OtpCode) -> OtpCode:
        self.db.add(otp)
        self.db.flush()
        return otp

    def latest(
        self, user_id: uuid.UUID, purpose: str, *, for_update: bool = False
    ) -> OtpCode | None:
        query = (
            select(OtpCode)
            .where(OtpCode.user_id == user_id, OtpCode.purpose == purpose)
            .order_by(OtpCode.created_at.desc(), OtpCode.id.desc())
            .limit(1)
        )
        if for_update:
            # Two guesses at the same moment must be counted one after the other.
            query = query.with_for_update().execution_options(populate_existing=True)
        return self.db.scalar(query)

    def cancel_active(self, user_id: uuid.UUID, purpose: str, now: datetime) -> None:
        self.db.execute(
            update(OtpCode)
            .where(
                OtpCode.user_id == user_id,
                OtpCode.purpose == purpose,
                OtpCode.consumed_at.is_(None),
            )
            .values(consumed_at=now)
        )
