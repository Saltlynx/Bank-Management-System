import uuid
from collections.abc import Collection, Mapping
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import event
from sqlalchemy.orm import Session

from app.core.enums import NotificationType, Role
from app.core.exceptions import NotFoundError
from app.modules.notifications import channels
from app.modules.notifications.channels import ChannelJob
from app.modules.notifications.models import Notification, NotificationPreference
from app.modules.notifications.repository import NotificationRepository
from app.modules.notifications.schemas import (
    NotificationRead,
    PreferencesRead,
    PreferencesUpdate,
)
from app.modules.notifications.stream import hub
from app.modules.users.service import UserService

_PENDING = "pending_notifications"
_JOBS = "pending_channel_jobs"
_HOOKED = "notifications_hooked"

# Only money alerts also go to email and SMS.
CHANNEL_TYPES = frozenset(
    {NotificationType.MONEY_IN.value, NotificationType.MONEY_OUT.value}
)
DEFAULT_EMAIL_ENABLED = True
DEFAULT_SMS_ENABLED = False


def _publish_pending(session: Session) -> None:
    """Runs after a successful commit: only now do browsers and channels hear."""
    for user_id, message in session.info.pop(_PENDING, []):
        hub.publish(user_id, message)
    jobs = session.info.pop(_JOBS, [])
    if jobs:
        channels.dispatch(jobs)


def _discard_pending(session: Session) -> None:
    """Runs after a rollback: the event never happened, so nobody is told."""
    session.info.pop(_PENDING, None)
    session.info.pop(_JOBS, None)


class NotificationService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = NotificationRepository(db)

    # ---------- creating (does NOT commit) ----------

    def notify_user(
        self,
        user_id: uuid.UUID,
        type_: NotificationType,
        title: str,
        body: str,
        data: dict[str, Any] | None = None,
        *,
        phone: str | None = None,
    ) -> Notification:
        """Add a notification. The caller commits together with its own work.

        `data` must hold only JSON-friendly values and never secrets.
        `phone` is where an SMS goes, if the user turned SMS on.
        """
        phones = {user_id: phone} if phone else None
        return self.notify_users([user_id], type_, title, body, data, phones=phones)[0]

    def notify_users(
        self,
        user_ids: Collection[uuid.UUID],
        type_: NotificationType,
        title: str,
        body: str,
        data: dict[str, Any] | None = None,
        *,
        phones: Mapping[uuid.UUID, str] | None = None,
    ) -> list[Notification]:
        notifications = [
            Notification(
                user_id=user_id,
                type=type_.value,
                title=title[:120],
                body=body[:500],
                data=data or {},
            )
            for user_id in dict.fromkeys(user_ids)  # drops duplicates, keeps order
        ]
        if not notifications:
            return []

        self.repo.add_all(notifications)
        self._queue_live_delivery(notifications)
        self._queue_channels(notifications, type_, phones or {})
        return notifications

    def notify_roles(
        self,
        roles: Collection[Role],
        type_: NotificationType,
        title: str,
        body: str,
        data: dict[str, Any] | None = None,
        *,
        exclude_user_id: uuid.UUID | None = None,
    ) -> list[Notification]:
        """Notify every active user who has one of the roles."""
        recipients = [
            user.id
            for user in UserService(self.db).list_active_by_roles(roles)
            if user.id != exclude_user_id
        ]
        return self.notify_users(recipients, type_, title, body, data)

    def _ensure_hooked(self) -> None:
        if not self.db.info.get(_HOOKED):
            event.listen(self.db, "after_commit", _publish_pending)
            event.listen(self.db, "after_rollback", _discard_pending)
            self.db.info[_HOOKED] = True

    def _queue_live_delivery(self, notifications: list[Notification]) -> None:
        self._ensure_hooked()
        pending = self.db.info.setdefault(_PENDING, [])
        for notification in notifications:
            message = NotificationRead.model_validate(notification).model_dump(
                mode="json"
            )
            pending.append((notification.user_id, message))

    def _queue_channels(
        self,
        notifications: list[Notification],
        type_: NotificationType,
        phones: Mapping[uuid.UUID, str],
    ) -> None:
        if type_.value not in CHANNEL_TYPES:
            return

        users = UserService(self.db)
        jobs: list[ChannelJob] = []
        for notification in notifications:
            prefs = self.get_preferences(notification.user_id)
            if prefs.email_enabled:
                email = users.get_user(notification.user_id).email
                jobs.append(
                    ChannelJob("email", email, notification.title, notification.body)
                )
            phone = phones.get(notification.user_id)
            if prefs.sms_enabled and phone:
                jobs.append(
                    ChannelJob("sms", phone, notification.title, notification.body)
                )

        if jobs:
            self._ensure_hooked()
            self.db.info.setdefault(_JOBS, []).extend(jobs)

    # ---------- reading ----------

    def list_notifications(
        self,
        user_id: uuid.UUID,
        limit: int = 20,
        offset: int = 0,
        unread_only: bool = False,
    ) -> list[Notification]:
        return self.repo.list(user_id, limit, offset, unread_only)

    def unread_count(self, user_id: uuid.UUID) -> int:
        return self.repo.unread_count(user_id)

    def mark_read(self, notification_id: uuid.UUID, user_id: uuid.UUID) -> Notification:
        notification = self.repo.get_for_user(notification_id, user_id)
        if notification is None:
            # Someone else's notification looks exactly like a missing one.
            raise NotFoundError("Notification not found")
        if notification.read_at is None:
            notification.read_at = datetime.now(UTC)
            self.db.commit()
            self.db.refresh(notification)
        return notification

    def mark_all_read(self, user_id: uuid.UUID) -> int:
        updated = self.repo.mark_all_read(user_id, datetime.now(UTC))
        self.db.commit()
        return updated

    # ---------- preferences ----------

    def get_preferences(self, user_id: uuid.UUID) -> PreferencesRead:
        row = self.repo.get_preference(user_id)
        if row is None:
            return PreferencesRead(
                email_enabled=DEFAULT_EMAIL_ENABLED, sms_enabled=DEFAULT_SMS_ENABLED
            )
        return PreferencesRead.model_validate(row)

    def set_preferences(
        self, user_id: uuid.UUID, data: PreferencesUpdate
    ) -> PreferencesRead:
        row = self.repo.get_preference(user_id)
        if row is None:
            row = NotificationPreference(
                user_id=user_id,
                email_enabled=data.email_enabled,
                sms_enabled=data.sms_enabled,
            )
            self.repo.add_preference(row)
        else:
            row.email_enabled = data.email_enabled
            row.sms_enabled = data.sms_enabled
        self.db.commit()
        self.db.refresh(row)
        return PreferencesRead.model_validate(row)
