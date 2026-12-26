from decimal import Decimal

from app.core.config import settings
from app.core.enums import Role
from app.modules.transactions.schemas import TransferCreate
from app.modules.users.models import User
from app.utils.money import to_money

STEP_UP_HEADER = "X-Step-Up-Code"


def requires_step_up(user: User, amount: Decimal) -> bool:
    """Customers need a code for large transfers. Staff use manager approval later."""
    return user.role == Role.CUSTOMER and amount >= settings.STEP_UP_THRESHOLD


def transfer_context(data: TransferCreate) -> str:
    """The code only works for exactly this transfer."""
    return (
        f"{data.source_account_id}:{data.destination_account_id}:"
        f"{to_money(data.amount)}"
    )
