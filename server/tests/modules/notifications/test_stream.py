import asyncio
import threading
import uuid
from typing import Any

from app.modules.notifications.stream import NotificationHub, event_stream


def test_message_from_another_thread_reaches_the_subscriber() -> None:
    async def scenario() -> dict[str, Any]:
        hub = NotificationHub()
        user_id = uuid.uuid4()
        queue = hub.subscribe(user_id)
        threading.Thread(target=hub.publish, args=(user_id, {"hello": "world"})).start()
        return await asyncio.wait_for(queue.get(), timeout=2)

    assert asyncio.run(scenario()) == {"hello": "world"}


def test_only_the_addressed_user_receives_it() -> None:
    async def scenario() -> bool:
        hub = NotificationHub()
        mine, other = uuid.uuid4(), uuid.uuid4()
        queue = hub.subscribe(other)
        hub.publish(mine, {"secret": True})
        await asyncio.sleep(0.05)
        return queue.empty()

    assert asyncio.run(scenario()) is True


def test_every_open_tab_of_a_user_receives_it() -> None:
    async def scenario() -> list[dict[str, Any]]:
        hub = NotificationHub()
        user_id = uuid.uuid4()
        tabs = [hub.subscribe(user_id), hub.subscribe(user_id)]
        hub.publish(user_id, {"n": 1})
        return [await asyncio.wait_for(tab.get(), timeout=2) for tab in tabs]

    assert asyncio.run(scenario()) == [{"n": 1}, {"n": 1}]


def test_unsubscribe_stops_delivery() -> None:
    async def scenario() -> int:
        hub = NotificationHub()
        user_id = uuid.uuid4()
        queue = hub.subscribe(user_id)
        hub.unsubscribe(user_id, queue)
        hub.publish(user_id, {"n": 1})
        return hub.subscriber_count(user_id)

    assert asyncio.run(scenario()) == 0


def test_publish_without_subscribers_is_harmless() -> None:
    NotificationHub().publish(uuid.uuid4(), {"n": 1})


def test_event_stream_sends_data_and_cleans_up() -> None:
    async def scenario() -> tuple[str, str, int]:
        hub = NotificationHub()
        user_id = uuid.uuid4()
        stream = event_stream(hub, user_id, keepalive=5, max_seconds=5)
        first = await anext(stream)
        hub.publish(user_id, {"title": "Hi"})
        second = await anext(stream)
        await stream.aclose()
        return first, second, hub.subscriber_count(user_id)

    first, second, remaining = asyncio.run(scenario())

    assert first == ": connected\n\n"
    assert second == 'data: {"title": "Hi"}\n\n'
    assert remaining == 0


def test_event_stream_sends_keepalives_and_ends_by_itself() -> None:
    async def scenario() -> list[str]:
        hub = NotificationHub()
        return [
            chunk
            async for chunk in event_stream(
                hub, uuid.uuid4(), keepalive=0.02, max_seconds=0.1
            )
        ]

    chunks = asyncio.run(scenario())

    assert chunks[0] == ": connected\n\n"
    assert ": keepalive\n\n" in chunks
