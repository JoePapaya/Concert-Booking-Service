import re
import secrets
from dataclasses import dataclass

from domain.exceptions import InvalidBookingNumberError

_BOOKING_NUMBER_PATTERN = re.compile(r"^BK-[A-Z0-9]+$")


@dataclass(frozen=True)
class BookingNumber:
    """Bookingens offentlige reference, fx "BK-3F9A01C2".

    Nye numre laves med `generate()`: kryptografisk tilfældige og derfor ikke-gætbare
    (i modsætning til fortløbende numre, hvor man kan gætte andres bookinger).
    """

    value: str

    def __post_init__(self):
        if not self.value or not _BOOKING_NUMBER_PATTERN.match(self.value):
            raise InvalidBookingNumberError(self.value)

    @classmethod
    def generate(cls) -> BookingNumber:
        return cls(f"BK-{secrets.token_hex(4).upper()}")

    def __str__(self) -> str:
        return self.value
