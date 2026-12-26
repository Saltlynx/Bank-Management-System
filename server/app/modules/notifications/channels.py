import logging
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import Any

from app.core.config import settings
from app.integrations import email as email_sender
from app.integrations import sms as sms_sender

logger = logging.getLogger(__name__)

_executor = ThreadPoolExecutor(max_workers=4, thread_name_prefix="channels")


@dataclass(frozen=True)
class ChannelJob:
    kind: str  # "email" or "sms"
    to: str
    title: str
    body: str


def _run(fn: Callable[..., Any], args: tuple[Any, ...]) -> None:
    try:
        fn(*args)
    except Exception:
        logger.exception("A notification channel failed")


def run_in_background(fn: Callable[..., Any], *args: Any) -> None:
    """Never blocks the request. The tests replace this with a direct call."""
    _executor.submit(_run, fn, args)


def deliver(job: ChannelJob) -> None:
    if job.kind == "email":
        email_sender.send_email(job.to, f"{settings.BANK_NAME}: {job.title}", job.body)
    else:
        sms_sender.send_sms(job.to, f"{settings.BANK_NAME}: {job.body}")


def dispatch(jobs: list[ChannelJob]) -> None:
    for job in jobs:
        run_in_background(deliver, job)
