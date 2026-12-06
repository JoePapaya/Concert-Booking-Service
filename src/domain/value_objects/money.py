"""Penge: præcis decimal-aritmetik og billetpriser."""

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from domain.exceptions import InvalidPriceError

TWO_PLACES = Decimal("0.01")


def to_money(value: Decimal | float | int | str) -> Decimal:
    """Konverterer til Decimal med 2 decimaler. Float konverteres via str for at undgå
    binære afrundingsfejl (fx 0.1 + 0.2 != 0.3)."""
    if isinstance(value, float):
        value = str(value)
    return Decimal(value).quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class TicketPrice:
    amount: Decimal
    currency: str = "DKK"

    def __post_init__(self):
        amount = to_money(self.amount)
        if amount < 0:
            raise InvalidPriceError(amount)
        # frozen dataclass: vi skal bruge object.__setattr__ for at normalisere værdien
        object.__setattr__(self, "amount", amount)
