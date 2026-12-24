from fastapi import APIRouter

from app.modules.accounts.router import router as accounts_router
from app.modules.audit.router import router as audit_router
from app.modules.auth.router import router as auth_router
from app.modules.customers.router import router as customers_router
from app.modules.ledger.router import router as ledger_router
from app.modules.notifications.router import router as notifications_router
from app.modules.reports.router import router as reports_router
from app.modules.transactions.router import router as transactions_router
from app.modules.users.router import router as users_router

api_router = APIRouter(prefix="/api/v1")

api_router.include_router(auth_router)
api_router.include_router(users_router)
api_router.include_router(customers_router)
api_router.include_router(accounts_router)
api_router.include_router(ledger_router)
api_router.include_router(transactions_router)
api_router.include_router(audit_router)
api_router.include_router(reports_router)
api_router.include_router(notifications_router)
