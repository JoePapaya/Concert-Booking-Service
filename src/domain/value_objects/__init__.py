"""Value objects: uforanderlige (immutable) objekter, der defineres af deres værdi.

`@dataclass(frozen=True)` gør objektet immutable, så det ikke ved en fejl kan ændres
senere i koden. To value objects med samme værdier er lig hinanden (strukturel lighed),
i modsætning til entiteter, der identificeres ved deres id.

Hvert value object ejer reglerne for sin egen værdi. De er opdelt i én fil pr. begreb;
alt re-eksporteres herfra, så resten af koden blot skriver
`from domain.value_objects import Email`.
"""

from .booking_number import BookingNumber
from .email import Email
from .money import TicketPrice, to_money
from .name import Name
from .password import Password, PasswordHash
from .ticket_quantity import MAX_TICKETS_PER_BOOKING, TicketQuantity
from .time_slot import TimeSlot

__all__ = [
    "MAX_TICKETS_PER_BOOKING",
    "BookingNumber",
    "Email",
    "Name",
    "Password",
    "PasswordHash",
    "TicketPrice",
    "TicketQuantity",
    "TimeSlot",
    "to_money",
]
