import uuid
from datetime import date

from fastapi import APIRouter

from app.core.dependencies import CurrentUser, DbSession
from app.modules.reports.schemas import AccountStatement
from app.modules.reports.service import ReportService
from app.utils.pagination import PaginationParams

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get("/accounts/{account_id}/statement", response_model=AccountStatement)
def account_statement(
    account_id: uuid.UUID,
    date_from: date,
    date_to: date,
    db: DbSession,
    user: CurrentUser,
    page: PaginationParams,
) -> AccountStatement:
    return ReportService(db).account_statement(
        account_id,
        user,
        date_from,
        date_to,
        limit=page.limit,
        offset=page.offset,
    )
