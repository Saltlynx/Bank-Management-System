import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.core.dependencies import DbSession, require_permission
from app.core.permissions import Permission
from app.modules.audit.models import AuditLog
from app.modules.audit.schemas import AuditLogRead
from app.modules.audit.service import AuditService
from app.modules.users.models import User
from app.utils.pagination import PaginationParams

router = APIRouter(prefix="/audit", tags=["Audit"])

CanViewAudit = Annotated[User, Depends(require_permission(Permission.VIEW_AUDIT_LOG))]


@router.get("/logs", response_model=list[AuditLogRead])
def list_logs(
    db: DbSession,
    _admin: CanViewAudit,
    page: PaginationParams,
    action: Annotated[str | None, Query(max_length=50)] = None,
    user_id: uuid.UUID | None = None,
    entity_type: Annotated[str | None, Query(max_length=50)] = None,
    entity_id: uuid.UUID | None = None,
) -> list[AuditLog]:
    return AuditService(db).list_logs(
        page.limit,
        page.offset,
        user_id=user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
    )
