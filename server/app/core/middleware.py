import logging
import threading
import time
import uuid
from collections import defaultdict, deque
from collections.abc import Callable, MutableMapping
from typing import Any

from fastapi import Request
from starlette.datastructures import MutableHeaders

from app.core.exceptions import TooManyRequestsError
from app.core.logging import request_id_ctx

logger = logging.getLogger("app.request")

Scope = MutableMapping[str, Any]
Message = MutableMapping[str, Any]


class RequestContextMiddleware:
    """Give each request an ID, return it in a header, and log one line."""

    def __init__(self, app: Callable[..., Any]) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Any, send: Any) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request_id = uuid.uuid4().hex  # always ours, never copied from the client
        token = request_id_ctx.set(request_id)
        started = time.perf_counter()
        status_code = 500  # stays 500 if the app crashes before responding

        async def send_with_request_id(message: Message) -> None:
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message["status"]
                MutableHeaders(scope=message)["X-Request-ID"] = request_id
            await send(message)

        try:
            await self.app(scope, receive, send_with_request_id)
        finally:
            logger.info(
                "%s %s -> %s (%.1f ms)",
                scope["method"],
                scope["path"],
                status_code,
                (time.perf_counter() - started) * 1000,
            )
            request_id_ctx.reset(token)


class RateLimiter:
    """Allow at most `max_requests` per key in a sliding time window."""

    def __init__(self, max_requests: int, window_seconds: float) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str) -> None:
        now = time.monotonic()
        with self._lock:
            hits = self._hits[key]
            while hits and now - hits[0] >= self.window_seconds:
                hits.popleft()
            if len(hits) >= self.max_requests:
                raise TooManyRequestsError()
            hits.append(now)

    def reset(self) -> None:
        with self._lock:
            self._hits.clear()


def rate_limit(limiter: RateLimiter) -> Callable[[Request], None]:
    """Build a FastAPI dependency that limits requests per client address."""

    def dependency(request: Request) -> None:
        client = request.client.host if request.client else "unknown"
        limiter.check(f"{request.url.path}:{client}")

    return dependency


# 10 login attempts per minute per client address.
login_limiter = RateLimiter(max_requests=10, window_seconds=60)
login_rate_limit = rate_limit(login_limiter)
# 30 account-number lookups per minute per user.
lookup_limiter = RateLimiter(max_requests=30, window_seconds=60)
# 5 password-change attempts per 5 minutes per user.
password_limiter = RateLimiter(max_requests=5, window_seconds=300)
# Password reset: 5 code requests and 10 attempts per 15 minutes per address.
forgot_limiter = RateLimiter(max_requests=5, window_seconds=900)
forgot_rate_limit = rate_limit(forgot_limiter)
reset_limiter = RateLimiter(max_requests=10, window_seconds=900)
reset_rate_limit = rate_limit(reset_limiter)


# Large transfers: 5 confirmation-code requests per 15 minutes per user.
step_up_limiter = RateLimiter(max_requests=5, window_seconds=900)

# Account activation: 10 attempts per 15 minutes per address.
activate_limiter = RateLimiter(max_requests=10, window_seconds=900)
activate_rate_limit = rate_limit(activate_limiter)
