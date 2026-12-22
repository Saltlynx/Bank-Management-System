import hashlib
import json
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError
from app.modules.transactions.models import IdempotencyKey
from app.modules.transactions.schemas import CashOperation, TransferCreate
from app.utils.money import to_money


def hash_request(kind: str, payload: CashOperation | TransferCreate) -> str:
    """A fingerprint of the request, so a reused key with new data is detected."""
    body = payload.model_dump(mode="json")
    body["amount"] = str(to_money(payload.amount))  # "10" and "10.00" are the same
    body["kind"] = kind
    encoded = json.dumps(body, sort_keys=True).encode()
    return hashlib.sha256(encoded).hexdigest()


class IdempotencyService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def find(self, user_id: uuid.UUID, key: str, request_hash: str) -> uuid.UUID | None:
        """Return the stored transaction ID for this key, or None if it is new."""
        row = self.db.scalar(
            select(IdempotencyKey).where(
                IdempotencyKey.user_id == user_id, IdempotencyKey.key == key
            )
        )
        if row is None:
            return None
        if row.request_hash != request_hash:
            raise ConflictError(
                "This Idempotency-Key was already used with a different request"
            )
        return row.transaction_id

    @staticmethod
    def build(user_id: uuid.UUID, key: str, request_hash: str) -> IdempotencyKey:
        """Create the record. The transaction ID is filled in just before commit."""
        return IdempotencyKey(user_id=user_id, key=key, request_hash=request_hash)
