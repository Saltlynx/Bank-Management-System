import logging
import time

import pytest
from fastapi.testclient import TestClient

from app.core.exceptions import TooManyRequestsError
from app.core.logging import RequestIdFilter, request_id_ctx
from app.core.middleware import RateLimiter


def test_response_has_a_request_id(client: TestClient) -> None:
    response = client.get("/health")

    request_id = response.headers["x-request-id"]
    assert len(request_id) == 32
    assert int(request_id, 16) >= 0  # it is hexadecimal


def test_each_request_gets_a_different_id(client: TestClient) -> None:
    first = client.get("/health").headers["x-request-id"]
    second = client.get("/health").headers["x-request-id"]

    assert first != second


def test_client_cannot_choose_the_request_id(client: TestClient) -> None:
    response = client.get("/health", headers={"X-Request-ID": "evil-value"})

    assert response.headers["x-request-id"] != "evil-value"


def test_log_filter_adds_the_current_request_id() -> None:
    token = request_id_ctx.set("abc123")
    try:
        record = logging.LogRecord("app", logging.INFO, "file.py", 1, "msg", None, None)

        assert RequestIdFilter().filter(record) is True
        assert record.request_id == "abc123"  # type: ignore[attr-defined]
    finally:
        request_id_ctx.reset(token)


def test_limiter_blocks_after_the_maximum() -> None:
    limiter = RateLimiter(max_requests=2, window_seconds=60)
    limiter.check("a")
    limiter.check("a")

    with pytest.raises(TooManyRequestsError):
        limiter.check("a")


def test_limiter_counts_each_key_separately() -> None:
    limiter = RateLimiter(max_requests=1, window_seconds=60)
    limiter.check("a")

    limiter.check("b")  # a different client: allowed


def test_limiter_allows_requests_again_after_the_window() -> None:
    limiter = RateLimiter(max_requests=1, window_seconds=0.05)
    limiter.check("a")
    time.sleep(0.06)

    limiter.check("a")


def test_login_is_rate_limited(client: TestClient) -> None:
    body = {"email": "nobody@bank.com", "password": "wrong-password"}

    statuses = [
        client.post("/api/v1/auth/login", json=body).status_code for _ in range(11)
    ]

    assert statuses[:10] == [401] * 10
    assert statuses[10] == 429


def test_rate_limit_error_uses_the_standard_json(client: TestClient) -> None:
    body = {"email": "nobody@bank.com", "password": "wrong-password"}
    for _ in range(10):
        client.post("/api/v1/auth/login", json=body)

    response = client.post("/api/v1/auth/login", json=body)

    assert response.status_code == 429
    assert response.json()["error"]["code"] == "too_many_requests"
