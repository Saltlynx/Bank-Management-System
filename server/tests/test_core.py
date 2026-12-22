from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.enums import AccountStatus, Role
from app.core.exceptions import (
    InsufficientFundsError,
    NotFoundError,
    register_exception_handlers,
)


def build_test_app() -> FastAPI:
    app = FastAPI()
    register_exception_handlers(app)

    @app.get("/not-found")
    def not_found() -> None:
        raise NotFoundError("Account not found")

    @app.get("/no-money")
    def no_money() -> None:
        raise InsufficientFundsError()

    @app.get("/crash")
    def crash() -> None:
        raise RuntimeError("secret internal detail")

    return app


def test_enum_values_behave_like_strings() -> None:
    assert Role.ADMIN == "admin"
    assert AccountStatus("frozen") is AccountStatus.FROZEN


def test_app_error_returns_clean_json() -> None:
    client = TestClient(build_test_app())

    response = client.get("/not-found")

    assert response.status_code == 404
    assert response.json() == {
        "error": {"code": "not_found", "message": "Account not found"}
    }


def test_insufficient_funds_uses_default_message() -> None:
    client = TestClient(build_test_app())

    response = client.get("/no-money")

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "insufficient_funds"


def test_unexpected_error_hides_details() -> None:
    client = TestClient(build_test_app(), raise_server_exceptions=False)

    response = client.get("/crash")

    assert response.status_code == 500
    assert response.json()["error"]["message"] == "Internal server error"
    assert "secret" not in response.text
