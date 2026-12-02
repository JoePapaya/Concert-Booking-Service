"""Value objects: uforanderlige (immutable) objekter, der defineres af deres værdi.

`@dataclass(frozen=True)` gør objektet immutable, så det ikke ved en fejl kan ændres
senere i koden. To value objects med samme værdier er lig hinanden (strukturel lighed),
i modsætning til entiteter, der identificeres ved deres id.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal

from domain.clock import ensure_utc
from domain.exceptions import InvalidPriceError, InvalidTimeRangeError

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


@dataclass(frozen=True)
class TimeSlot:
    """Et halvåbent tidsinterval [start, end)."""

    start: datetime
    end: datetime

    def __post_init__(self):
        start = ensure_utc(self.start)
        end = ensure_utc(self.end)
        if end <= start:
            raise InvalidTimeRangeError(start, end)
        object.__setattr__(self, "start", start)
        object.__setattr__(self, "end", end)

    @property
    def duration(self) -> timedelta:
        return self.end - self.start

    def overlaps(self, other: TimeSlot) -> bool:
        """To halvåbne intervaller [a, b) og [c, d) overlapper hvis a < d og c < b.

        Et event der slutter kl. 22:00 overlapper derfor IKKE et event der starter kl. 22:00.
        Kompleksitet: O(1).
        """
        return self.start < other.end and other.start < self.end
