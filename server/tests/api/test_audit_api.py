from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.enums import Role
from app.modules.audit.service import AuditService
from tests.factories import PASSWORD, auth_headers, create_user

URL = "/api/v1/audit/logs"


def test_admin_can_read_the_audit_log(client: TestClient, db: Session) -> None:
    admin = create_user(db, Role.ADMIN)
    create_user(db, Role.TELLER)
    client.post(
        "/api/v1/auth/login",
        json={"email": "teller.test@bank.com", "password": PASSWORD},
    )

    response = client.get(
        f"{URL}?action=auth.login_success", headers=auth_headers(admin)
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["action"] == "auth.login_success"


def test_teller_and_manager_cannot_read_the_audit_log(
    client: TestClient, db: Session
) -> None:
    for role in (Role.TELLER, Role.MANAGER, Role.CUSTOMER):
        user = create_user(db, role)

        response = client.get(URL, headers=auth_headers(user))

        assert response.status_code == 403


def test_audit_log_requires_a_token(client: TestClient) -> None:
    assert client.get(URL).status_code == 401


def test_failed_login_is_recorded_without_the_password(
    client: TestClient, db: Session
) -> None:
    admin = create_user(db, Role.ADMIN)

    client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@bank.com", "password": "my-secret-guess"},
    )

    response = client.get(
        f"{URL}?action=auth.login_failed", headers=auth_headers(admin)
    )
    body = response.json()
    assert len(body) == 1
    assert body[0]["details"] == {"email": "nobody@bank.com"}
    assert body[0]["user_id"] is None
    assert "my-secret-guess" not in response.text


def test_wrong_password_for_real_user_is_linked_to_that_user(
    client: TestClient, db: Session
) -> None:
    admin = create_user(db, Role.ADMIN)
    teller = create_user(db, Role.TELLER)

    client.post(
        "/api/v1/auth/login",
        json={"email": teller.email, "password": "wrong-password"},
    )

    logs = AuditService(db).list_logs(user_id=teller.id, action="auth.login_failed")
    assert len(logs) == 1
    assert admin.id != teller.id


def test_filter_by_entity_and_pagination(client: TestClient, db: Session) -> None:
    admin = create_user(db, Role.ADMIN)
    teller = create_user(db, Role.TELLER)
    client.patch(
        f"/api/v1/users/{teller.id}",
        json={"full_name": "Renamed Teller"},
        headers=auth_headers(admin),
    )

    response = client.get(
        f"{URL}?entity_type=user&entity_id={teller.id}&limit=1",
        headers=auth_headers(admin),
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["action"] == "user.updated"


def test_invalid_limit_returns_422(client: TestClient, db: Session) -> None:
    admin = create_user(db, Role.ADMIN)

    response = client.get(f"{URL}?limit=0", headers=auth_headers(admin))

    assert response.status_code == 422
