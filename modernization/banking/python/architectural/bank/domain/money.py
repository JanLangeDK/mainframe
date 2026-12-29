"""Exact decimal money and the rounding rules R1 and R2 (half away from zero)."""
from decimal import ROUND_HALF_UP, Decimal, localcontext

ZERO = Decimal(0)
CENT = Decimal("0.01")
MICRO = Decimal("0.000001")


def cents(value: Decimal) -> Decimal:
    """R2: round to the cent."""
    return value.quantize(CENT, ROUND_HALF_UP)


def daily_interest(amount: Decimal, annual_rate: Decimal) -> Decimal:
    """R1: amount x rate / 365 rounded to 6 decimals, exact before rounding."""
    with localcontext() as ctx:
        ctx.prec = 50
        return (amount * annual_rate / 365).quantize(MICRO, ROUND_HALF_UP)
