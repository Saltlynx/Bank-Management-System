import uuid

from fastapi import APIRouter
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import StreamingResponse

from app.core.database import SessionLocal
from app.core.dependencies import (
    AccessPayload,
    CurrentUser,
    DbSession,
    get_current_user,
)
from app.modules.notifications.models import Notification
from app.modules.notifications.schemas import (
    NotificationRead,
    PreferencesRead,
    PreferencesUpdate,
    UnreadCount,
)
from app.modules.notifications.service import NotificationService
from app.modules.notifications.stream import event_stream, hub
from app.utils.pagination import PaginationParams

router = APIRouter(prefix="/notifications", tags=["Notifications"])


def _authenticate(payload: dict) -> uuid.UUID:
    """Check the user and session with a short session of our own.

    A stream stays open for many minutes, so it must not hold the request's
    database connection while it waits.
    """
    with SessionLocal() as db:
        return get_current_user(payload, db).id


@router.get("/stream")
async def stream(payload: AccessPayload) -> StreamingResponse:
    user_id = await run_in_threadpool(_authenticate, payload)
    return StreamingResponse(
        event_stream(hub, user_id),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("", response_model=list[NotificationRead])
def list_notifications(
    db: DbSession,
    user: CurrentUser,
    page: PaginationParams,
    unread_only: bool = False,
) -> list[Notification]:
    return NotificationService(db).list_notifications(
        user.id, page.limit, page.offset, unread_only
    )


@router.get("/unread-count", response_model=UnreadCount)
def unread_count(db: DbSession, user: CurrentUser) -> UnreadCount:
    return UnreadCount(count=NotificationService(db).unread_count(user.id))


@router.post("/read-all", status_code=204)
def mark_all_read(db: DbSession, user: CurrentUser) -> None:
    NotificationService(db).mark_all_read(user.id)


@router.post("/{notification_id}/read", response_model=NotificationRead)
def mark_read(
    notification_id: uuid.UUID, db: DbSession, user: CurrentUser
) -> Notification:
    return NotificationService(db).mark_read(notification_id, user.id)


@router.get("/preferences", response_model=PreferencesRead)
def get_preferences(db: DbSession, user: CurrentUser) -> PreferencesRead:
    return NotificationService(db).get_preferences(user.id)


@router.put("/preferences", response_model=PreferencesRead)
def set_preferences(
    data: PreferencesUpdate, db: DbSession, user: CurrentUser
) -> PreferencesRead:
    return NotificationService(db).set_preferences(user.id, data)
