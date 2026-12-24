from decimal import ROUND_HALF_EVEN, Decimal

from app.core.config import settings

CENT = Decimal("0.01")
ZERO = Decimal("0.00")


def to_money(value: Decimal | int | str) -> Decimal:
    """Convert a value to a Decimal with exactly 2 decimal places.

    Floats are rejected on purpose: 0.1 + 0.2 != 0.3 in binary floating point.
    """
    if isinstance(value, float):
        raise TypeError("Money must be a Decimal, int or str, never a float")
    return Decimal(value).quantize(CENT, rounding=ROUND_HALF_EVEN)


def format_amount(value: Decimal) -> str:
    """For messages: 1250.5 becomes "1,250.50 ETB"."""
    return f"{to_money(value):,.2f} {settings.CURRENCY_CODE}"
