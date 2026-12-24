import asyncio
import json
import logging
import threading
import uuid
from collections.abc import AsyncIterator
from dataclasses import dataclass
from typing import Any

logger = logging.getLogger(__name__)

KEEPALIVE_SECONDS = 25.0
# The stream is closed now and then, so the client reconnects with a fresh token
# and the server re-checks that the user and session are still valid.
MAX_STREAM_SECONDS = 20 * 60.0
QUEUE_SIZE = 100


@dataclass(frozen=True)
class _Subscriber:
    loop: asyncio.AbstractEventLoop
    queue: "asyncio.Queue[dict[str, Any]]"


class NotificationHub:
    """Delivers messages to the browser tabs a user has open, in this process."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._subscribers: dict[uuid.UUID, list[_Subscriber]] = {}

    def subscribe(self, user_id: uuid.UUID) -> "asyncio.Queue[dict[str, Any]]":
        """Call from inside the event loop."""
        subscriber = _Subscriber(
            asyncio.get_running_loop(), asyncio.Queue(maxsize=QUEUE_SIZE)
        )
        with self._lock:
            self._subscribers.setdefault(user_id, []).append(subscriber)
        return subscriber.queue

    def unsubscribe(
        self, user_id: uuid.UUID, queue: "asyncio.Queue[dict[str, Any]]"
    ) -> None:
        with self._lock:
            remaining = [
                s for s in self._subscribers.get(user_id, []) if s.queue is not queue
            ]
            if remaining:
                self._subscribers[user_id] = remaining
            else:
                self._subscribers.pop(user_id, None)

    def subscriber_count(self, user_id: uuid.UUID) -> int:
        with self._lock:
            return len(self._subscribers.get(user_id, []))

    def publish(self, user_id: uuid.UUID, message: dict[str, Any]) -> None:
        """Safe to call from any thread. Never raises."""
        with self._lock:
            targets = list(self._subscribers.get(user_id, []))
        for subscriber in targets:
            try:
                subscriber.loop.call_soon_threadsafe(
                    self._put, subscriber.queue, message
                )
            except RuntimeError:  # that tab's event loop is already closed
                logger.debug("Dropped a message for a closed stream")

    @staticmethod
    def _put(queue: "asyncio.Queue[dict[str, Any]]", message: dict[str, Any]) -> None:
        try:
            queue.put_nowait(message)
        except asyncio.QueueFull:
            # A stuck client misses a live push. The bell still shows it on refresh.
            logger.warning("Stream queue full, dropping a message")


hub = NotificationHub()


async def event_stream(
    source: NotificationHub,
    user_id: uuid.UUID,
    *,
    keepalive: float = KEEPALIVE_SECONDS,
    max_seconds: float = MAX_STREAM_SECONDS,
) -> AsyncIterator[str]:
    """Yield Server-Sent Events text for one open browser tab."""
    queue = source.subscribe(user_id)
    loop = asyncio.get_running_loop()
    deadline = loop.time() + max_seconds
    try:
        yield ": connected\n\n"
        while (remaining := deadline - loop.time()) > 0:
            try:
                message = await asyncio.wait_for(
                    queue.get(), timeout=min(keepalive, remaining)
                )
            except TimeoutError:
                yield ": keepalive\n\n"  # keeps proxies from closing the connection
                continue
            yield f"data: {json.dumps(message)}\n\n"
    finally:
        source.unsubscribe(user_id, queue)
