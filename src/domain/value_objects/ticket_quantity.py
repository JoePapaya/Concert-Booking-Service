from dataclasses import dataclass

from domain.exceptions import InvalidQuantityError

MAX_TICKETS_PER_BOOKING = 10


@dataclass(frozen=True)
class TicketQuantity:
    """Antal billetter i én booking: mindst 1 og højst MAX_TICKETS_PER_BOOKING."""

    value: int

    def __post_init__(self):
        if self.value < 1 or self.value > MAX_TICKETS_PER_BOOKING:
            raise InvalidQuantityError(self.value, MAX_TICKETS_PER_BOOKING)

    def __str__(self) -> str:
        return str(self.value)
