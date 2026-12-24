import uuid

import pytest
from sqlalchemy.orm import Session

from app.core.enums import NotificationType, Role
from app.core.exceptions import NotFoundError
from app.modules.notifications.service import NotificationService
from app.modules.notifications.stream import hub
from tests.factories import create_user

SYSTEM = NotificationType.SYSTEM


def test_notify_user_creates_an_unread_notification(db: Session) -> None:
    user = create_user(db, Role.CUSTOMER)

    notification = NotificationService(db).notify_user(
        user.id, SYSTEM, "Hello", "World", {"link": "/accounts"}
    )

    assert notification.read_at is None
    assert notification.data == {"link": "/accounts"}
    assert NotificationService(db).unread_count(user.id) == 1


def test_long_text_is_cut_to_fit(db: Session) -> None:
    user = create_user(db, Role.CUSTOMER)

    notification = NotificationService(db).notify_user(
        user.id, SYSTEM, "T" * 500, "B" * 900
    )

    assert len(notification.title) == 120
    assert len(notification.body) == 500


def test_notify_roles_reaches_only_active_users_of_those_roles(db: Session) -> None:
    manager = create_user(db, Role.MANAGER)
    admin = create_user(db, Role.ADMIN)
    gone = create_user(db, Role.MANAGER, email="manager2.test@bank.com")
    gone.is_active = False
    teller = create_user(db, Role.TELLER)
    db.flush()

    sent = NotificationService(db).notify_roles(
        {Role.MANAGER, Role.ADMIN}, SYSTEM, "Heads up", "Please look"
    )

    assert {n.user_id for n in sent} == {manager.id, admin.id}
    assert NotificationService(db).unread_count(gone.id) == 0
    assert NotificationService(db).unread_count(teller.id) == 0


def test_notify_roles_can_skip_the_sender(db: Session) -> None:
    first = create_user(db, Role.MANAGER)
    second = create_user(db, Role.MANAGER, email="manager2.test@bank.com")

    sent = NotificationService(db).notify_roles(
        {Role.MANAGER}, SYSTEM, "Hi", "There", exclude_user_id=first.id
    )

    assert [n.user_id for n in sent] == [second.id]


def test_listing_is_newest_first_and_private(db: Session) -> None:
    mine = create_user(db, Role.CUSTOMER)
    other = create_user(db, Role.TELLER)
    service = NotificationService(db)
    first = service.notify_user(mine.id, SYSTEM, "First", "1")
    second = service.notify_user(mine.id, SYSTEM, "Second", "2")
    service.notify_user(other.id, SYSTEM, "Not mine", "x")

    listed = service.list_notifications(mine.id)

    assert [n.id for n in listed] == [second.id, first.id]


def test_mark_read_and_unread_filter(db: Session) -> None:
    user = create_user(db, Role.CUSTOMER)
    service = NotificationService(db)
    first = service.notify_user(user.id, SYSTEM, "First", "1")
    service.notify_user(user.id, SYSTEM, "Second", "2")

    service.mark_read(first.id, user.id)

    assert service.unread_count(user.id) == 1
    assert len(service.list_notifications(user.id, unread_only=True)) == 1


def test_cannot_read_someone_elses_notification(db: Session) -> None:
    owner = create_user(db, Role.CUSTOMER)
    stranger = create_user(db, Role.TELLER)
    notification = NotificationService(db).notify_user(owner.id, SYSTEM, "A", "B")

    with pytest.raises(NotFoundError):
        NotificationService(db).mark_read(notification.id, stranger.id)

    assert notification.read_at is None


def test_missing_notification_is_not_found(db: Session) -> None:
    user = create_user(db, Role.CUSTOMER)

    with pytest.raises(NotFoundError):
        NotificationService(db).mark_read(uuid.uuid4(), user.id)


def test_mark_all_read_only_touches_my_notifications(db: Session) -> None:
    mine = create_user(db, Role.CUSTOMER)
    other = create_user(db, Role.TELLER)
    service = NotificationService(db)
    service.notify_user(mine.id, SYSTEM, "A", "1")
    service.notify_user(mine.id, SYSTEM, "B", "2")
    service.notify_user(other.id, SYSTEM, "C", "3")

    assert service.mark_all_read(mine.id) == 2

    assert service.unread_count(mine.id) == 0
    assert service.unread_count(other.id) == 1


def test_live_message_is_sent_only_after_commit(
    db: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    user = create_user(db, Role.CUSTOMER)
    sent: list[tuple[uuid.UUID, dict]] = []
    monkeypatch.setattr(hub, "publish", lambda uid, msg: sent.append((uid, msg)))

    NotificationService(db).notify_user(user.id, SYSTEM, "Hello", "World")
    assert sent == []  # saved, but not committed yet

    db.commit()

    assert len(sent) == 1
    assert sent[0][0] == user.id
    assert sent[0][1]["title"] == "Hello"


def test_nothing_is_sent_when_the_transaction_rolls_back(
    db: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    user = create_user(db, Role.CUSTOMER)
    sent: list[tuple[uuid.UUID, dict]] = []
    monkeypatch.setattr(hub, "publish", lambda uid, msg: sent.append((uid, msg)))

    NotificationService(db).notify_user(user.id, SYSTEM, "Hello", "World")
    db.rollback()
    db.commit()

    assert sent == []
