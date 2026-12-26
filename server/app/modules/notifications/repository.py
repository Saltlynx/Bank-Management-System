import uuid
from datetime import datetime

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.modules.notifications.models import Notification, NotificationPreference


class NotificationRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def add_all(self, notifications: list[Notification]) -> None:
        self.db.add_all(notifications)
        self.db.flush()

    def get_for_user(
        self, notification_id: uuid.UUID, user_id: uuid.UUID
    ) -> Notification | None:
        query = select(Notification).where(
            Notification.id == notification_id, Notification.user_id == user_id
        )
        return self.db.scalar(query)

    def list(
        self, user_id: uuid.UUID, limit: int, offset: int, unread_only: bool
    ) -> list[Notification]:
        query = select(Notification).where(Notification.user_id == user_id)
        if unread_only:
            query = query.where(Notification.read_at.is_(None))
        query = (
            query.order_by(Notification.created_at.desc(), Notification.id.desc())
            .limit(limit)
            .offset(offset)
        )
        return list(self.db.scalars(query))

    def unread_count(self, user_id: uuid.UUID) -> int:
        query = select(func.count(Notification.id)).where(
            Notification.user_id == user_id, Notification.read_at.is_(None)
        )
        return int(self.db.scalar(query) or 0)

    def mark_all_read(self, user_id: uuid.UUID, now: datetime) -> int:
        result = self.db.execute(
            update(Notification)
            .where(Notification.user_id == user_id, Notification.read_at.is_(None))
            .values(read_at=now)
        )
        return result.rowcount

    def get_preference(self, user_id: uuid.UUID) -> NotificationPreference | None:
        return self.db.get(NotificationPreference, user_id)

    def add_preference(self, row: NotificationPreference) -> None:
        self.db.add(row)
        self.db.flush()
