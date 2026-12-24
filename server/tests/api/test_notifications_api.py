import uuid

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.enums import NotificationType, Role
from app.modules.notifications.service import NotificationService
from tests.factories import auth_headers, create_user

URL = "/api/v1/notifications"
SYSTEM = NotificationType.SYSTEM


def test_user_sees_only_their_own_notifications(
    client: TestClient, db: Session
) -> None:
    mine = create_user(db, Role.CUSTOMER)
    other = create_user(db, Role.TELLER)
    service = NotificationService(db)
    service.notify_user(mine.id, SYSTEM, "For me", "yes")
    service.notify_user(other.id, SYSTEM, "For them", "no")

    response = client.get(URL, headers=auth_headers(mine))

    assert response.status_code == 200
    assert [n["title"] for n in response.json()] == ["For me"]


def test_unread_count_and_unread_filter(client: TestClient, db: Session) -> None:
    user = create_user(db, Role.CUSTOMER)
    service = NotificationService(db)
    first = service.notify_user(user.id, SYSTEM, "First", "1")
    service.notify_user(user.id, SYSTEM, "Second", "2")
    headers = auth_headers(user)

    assert client.get(f"{URL}/unread-count", headers=headers).json() == {"count": 2}

    client.post(f"{URL}/{first.id}/read", headers=headers)

    assert client.get(f"{URL}/unread-count", headers=headers).json() == {"count": 1}
    unread = client.get(URL, params={"unread_only": True}, headers=headers).json()
    assert [n["title"] for n in unread] == ["Second"]


def test_mark_read_returns_the_notification(client: TestClient, db: Session) -> None:
    user = create_user(db, Role.CUSTOMER)
    notification = NotificationService(db).notify_user(user.id, SYSTEM, "A", "B")

    response = client.post(f"{URL}/{notification.id}/read", headers=auth_headers(user))

    assert response.status_code == 200
    assert response.json()["read_at"] is not None


def test_cannot_mark_someone_elses_notification(
    client: TestClient, db: Session
) -> None:
    owner = create_user(db, Role.CUSTOMER)
    stranger = create_user(db, Role.TELLER)
    notification = NotificationService(db).notify_user(owner.id, SYSTEM, "A", "B")

    response = client.post(
        f"{URL}/{notification.id}/read", headers=auth_headers(stranger)
    )

    assert response.status_code == 404


def test_unknown_notification_returns_404(client: TestClient, db: Session) -> None:
    user = create_user(db, Role.CUSTOMER)

    response = client.post(f"{URL}/{uuid.uuid4()}/read", headers=auth_headers(user))

    assert response.status_code == 404


def test_mark_all_read(client: TestClient, db: Session) -> None:
    user = create_user(db, Role.CUSTOMER)
    service = NotificationService(db)
    service.notify_user(user.id, SYSTEM, "A", "1")
    service.notify_user(user.id, SYSTEM, "B", "2")
    headers = auth_headers(user)

    response = client.post(f"{URL}/read-all", headers=headers)

    assert response.status_code == 204
    assert client.get(f"{URL}/unread-count", headers=headers).json() == {"count": 0}


def test_notifications_require_a_token(client: TestClient) -> None:
    assert client.get(URL).status_code == 401
    assert client.get(f"{URL}/unread-count").status_code == 401
    assert client.get(f"{URL}/stream").status_code == 401


def test_invalid_limit_returns_422(client: TestClient, db: Session) -> None:
    user = create_user(db, Role.CUSTOMER)

    response = client.get(f"{URL}?limit=0", headers=auth_headers(user))

    assert response.status_code == 422
