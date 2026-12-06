from datetime import datetime
from decimal import Decimal

from domain.entities.event import Event
from domain.enums import BookingStatus
from domain.exceptions import BookingAlreadyCancelledError, EventAlreadyStartedError
from domain.value_objects import BookingNumber, TicketPrice, TicketQuantity, to_money


class Booking:
    """Entitet: en brugers reservation af en eller flere billetter til et event.

    Reglerne for de enkelte værdier ligger i value objects (`BookingNumber`,
    `TicketQuantity`, `TicketPrice`). Entiteten selv håndterer identitet og
    tilstandsændringer (annullering og ændring af antal).

    Annullering og ændring af antal påvirker altid eventets billetbeholdning. Derfor
    modtager metoderne eventet og "nu", så hele operationen - inkl. tjekket af om
    eventet er startet - afgøres samlet i domænet og ikke i use casen.

    Prisen pr. billet "fryses" på bookingtidspunktet, så senere prisændringer på eventet
    ikke påvirker allerede indgåede bookinger.
    """

    def __init__(
        self,
        id: int | None,
        booking_number: BookingNumber,
        assigned_event: int,
        assigned_user: int,
        quantity: TicketQuantity,
        unit_price: TicketPrice,
        booking_date: datetime,
        status: BookingStatus = BookingStatus.CONFIRMED,
    ):
        self._id = id
        self._booking_number = booking_number
        self._assigned_event = assigned_event
        self._assigned_user = assigned_user
        self._quantity = quantity
        self._unit_price = unit_price
        self._booking_date = booking_date
        self._status = BookingStatus(status)

    @property
    def id(self) -> int | None:
        return self._id

    @property
    def booking_number(self) -> BookingNumber:
        return self._booking_number

    @property
    def assigned_event(self) -> int:
        return self._assigned_event

    @property
    def assigned_user(self) -> int:
        return self._assigned_user

    @property
    def quantity(self) -> TicketQuantity:
        return self._quantity

    @property
    def unit_price(self) -> TicketPrice:
        return self._unit_price

    @property
    def total_price(self) -> Decimal:
        return to_money(self._unit_price.amount * self._quantity.value)

    @property
    def booking_date(self) -> datetime:
        return self._booking_date

    @property
    def status(self) -> BookingStatus:
        return self._status

    @property
    def is_active(self) -> bool:
        return self._status == BookingStatus.CONFIRMED

    def cancel(self, event: Event, now: datetime, allow_after_start: bool = False) -> None:
        """Annullerer bookingen og frigiver billetterne på eventet.

        Efter eventets start kan der kun annulleres med `allow_after_start=True`
        (use casen sætter den for admins - *hvem* der må, er et adgangsspørgsmål).
        """
        self._ensure_belongs_to(event)
        if event.has_started(now) and not allow_after_start:
            raise EventAlreadyStartedError(event.id)
        if not self.is_active:
            raise BookingAlreadyCancelledError(self._id)

        self._status = BookingStatus.CANCELLED
        event.release_tickets(self._quantity.value)

    def change_quantity(self, new_quantity: TicketQuantity, event: Event, now: datetime) -> None:
        """Ændrer antal billetter og justerer eventets beholdning tilsvarende.

        Rækkefølgen er vigtig: alle tjek (startet, annulleret, udsolgt) sker FØR noget
        ændres, så en fejl aldrig efterlader booking og event i en halv tilstand.
        """
        self._ensure_belongs_to(event)
        if event.has_started(now):
            raise EventAlreadyStartedError(event.id)
        if not self.is_active:
            raise BookingAlreadyCancelledError(self._id)

        delta = new_quantity.value - self._quantity.value  # kan være negativ -> almindelig int
        if delta > 0:
            event.reserve_tickets(delta)  # kaster SoldOutError før bookingen ændres
        elif delta < 0:
            event.release_tickets(-delta)
        self._quantity = new_quantity

    def _ensure_belongs_to(self, event: Event) -> None:
        # Beskytter mod programmeringsfejl: at justere billetter på det forkerte event.
        if event.id != self._assigned_event:
            raise ValueError(
                f"Booking {self._id} hører til event {self._assigned_event}, ikke {event.id}"
            )

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Booking):
            return NotImplemented
        if self._id is None or other._id is None:
            return self is other
        return self._id == other._id

    def __hash__(self) -> int:
        return hash(("Booking", self._id)) if self._id is not None else id(self)

    def __repr__(self) -> str:
        return (
            f"Booking(id={self._id!r}, number={self._booking_number.value!r}, "
            f"event={self._assigned_event}, qty={self._quantity.value}, status={self._status})"
        )
