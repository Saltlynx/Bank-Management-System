import pytest
from sqlalchemy.orm import Session

from app.core.enums import NotificationType, Role
from app.modules.notifications.schemas import PreferencesUpdate
from app.modules.notifications.service import NotificationService
from tests.factories import create_user

PHONE = "+251911223344"
MONEY = NotificationType.MONEY_IN


def test_money_alerts_go_by_email_by_default(db: Session, outbox: list) -> None:
    user = create_user(db, Role.CUSTOMER)

    NotificationService(db).notify_user(
        user.id, MONEY, "Money received", "You got 5.", phone=PHONE
    )
    db.commit()

    assert [mail[0] for mail in outbox] == [user.email]
    assert "Money received" in outbox[0][1]


def test_sms_is_off_by_default(db: Session, outbox: list) -> None:
    user = create_user(db, Role.CUSTOMER)

    NotificationService(db).notify_user(user.id, MONEY, "Hi", "Body", phone=PHONE)
    db.commit()

    assert not any(mail[0].endswith("@sms.local") for mail in outbox)


def test_sms_arrives_when_the_user_turns_it_on(db: Session, outbox: list) -> None:
    user = create_user(db, Role.CUSTOMER)
    service = NotificationService(db)
    service.set_preferences(
        user.id, PreferencesUpdate(email_enabled=False, sms_enabled=True)
    )

    service.notify_user(user.id, MONEY, "Hi", "Body", phone=PHONE)
    db.commit()

    assert [mail[0] for mail in outbox] == [f"{PHONE}@sms.local"]


def test_both_channels_can_be_turned_off(db: Session, outbox: list) -> None:
    user = create_user(db, Role.CUSTOMER)
    service = NotificationService(db)
    service.set_preferences(
        user.id, PreferencesUpdate(email_enabled=False, sms_enabled=False)
    )

    service.notify_user(user.id, MONEY, "Hi", "Body", phone=PHONE)
    db.commit()

    assert outbox == []
    assert service.unread_count(user.id) == 1  # the in-app message always exists


def test_other_notification_types_never_use_email(db: Session, outbox: list) -> None:
    user = create_user(db, Role.CUSTOMER)

    NotificationService(db).notify_user(user.id, NotificationType.SYSTEM, "Hi", "Body")
    db.commit()

    assert outbox == []


def test_nothing_is_sent_when_the_transaction_rolls_back(
    db: Session, outbox: list
) -> None:
    user = create_user(db, Role.CUSTOMER)

    NotificationService(db).notify_user(user.id, MONEY, "Hi", "Body", phone=PHONE)
    db.rollback()
    db.commit()

    assert outbox == []


def test_nothing_is_sent_before_the_commit(db: Session, outbox: list) -> None:
    user = create_user(db, Role.CUSTOMER)

    NotificationService(db).notify_user(user.id, MONEY, "Hi", "Body")

    assert outbox == []


def test_preferences_default_and_update(db: Session) -> None:
    user = create_user(db, Role.CUSTOMER)
    service = NotificationService(db)

    defaults = service.get_preferences(user.id)
    assert (defaults.email_enabled, defaults.sms_enabled) == (True, False)

    service.set_preferences(
        user.id, PreferencesUpdate(email_enabled=False, sms_enabled=True)
    )
    changed = service.set_preferences(
        user.id, PreferencesUpdate(email_enabled=True, sms_enabled=True)
    )

    assert (changed.email_enabled, changed.sms_enabled) == (True, True)


@pytest.mark.parametrize("path", ["/api/v1/notifications/preferences"])
def test_preferences_api(client, db: Session, path: str) -> None:
    from tests.factories import auth_headers

    user = create_user(db, Role.CUSTOMER)
    headers = auth_headers(user)

    assert client.get(path, headers=headers).json() == {
        "email_enabled": True,
        "sms_enabled": False,
    }
    response = client.put(
        path, json={"email_enabled": False, "sms_enabled": True}, headers=headers
    )
    assert response.status_code == 200
    assert client.get(path, headers=headers).json() == {
        "email_enabled": False,
        "sms_enabled": True,
    }
    assert client.get(path).status_code == 401
