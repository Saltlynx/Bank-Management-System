import uuid
from typing import Any

from sqlalchemy.orm import Session

from app.core.enums import AuditAction
from app.core.logging import request_id_ctx
from app.modules.audit.models import AuditLog
from app.modules.audit.repository import AuditRepository


class AuditService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = AuditRepository(db)

    def record(
        self,
        action: AuditAction,
        *,
        user_id: uuid.UUID | None = None,
        entity_type: str | None = None,
        entity_id: uuid.UUID | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        """Add an audit row. This does NOT commit: it is saved with the caller's work.

        `details` must hold only JSON-friendly values, so convert UUIDs and
        Decimals to strings first. Never put passwords or tokens in it.
        """
        self.repo.add(
            AuditLog(
                user_id=user_id,
                action=action.value,
                entity_type=entity_type,
                entity_id=entity_id,
                details=details or {},
                request_id=request_id_ctx.get(),
            )
        )

    def list_logs(
        self,
        limit: int = 50,
        offset: int = 0,
        *,
        user_id: uuid.UUID | None = None,
        action: str | None = None,
        entity_type: str | None = None,
        entity_id: uuid.UUID | None = None,
    ) -> list[AuditLog]:
        return self.repo.list(
            limit,
            offset,
            user_id=user_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
        )
