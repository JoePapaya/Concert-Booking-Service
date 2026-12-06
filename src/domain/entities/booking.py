from datetime import datetime
from decimal import Decimal

from domain.enums import BookingStatus
from domain.exceptions import BookingAlreadyCancelledError, InvalidQuantityError
from domain.value_objects import to_money

MAX_TICKETS_PER_BOOKING = 10


class Booking:
    """Entitet: en brugers reservation af en eller flere billetter til et event.

    Prisen pr. billet "fryses" på bookingtidspunktet, så senere prisændringer på eventet
    ikke påvirker allerede indgåede bookinger.
    """

    def __init__(
        self,
        id: int | None,
        booking_number: str,
        assigned_event: int,
        assigned_user: int,
        quantity: int,
        unit_price: Decimal,
        booking_date: datetime,
        status: BookingStatus = BookingStatus.CONFIRMED,
    ):
        self.validate_quantity(quantity)
        self._id = id
        self._booking_number = booking_number
        self._assigned_event = assigned_event
        self._assigned_user = assigned_user
        self._quantity = quantity
        self._unit_price = to_money(unit_price)
        self._booking_date = booking_date
        self._status = BookingStatus(status)

    @property
    def id(self) -> int | None:
        return self._id

    @property
    def booking_number(self) -> str:
        return self._booking_number

    @property
    def assigned_event(self) -> int:
        return self._assigned_event

    @property
    def assigned_user(self) -> int:
        return self._assigned_user

    @property
    def quantity(self) -> int:
        return self._quantity

    @property
    def unit_price(self) -> Decimal:
        return self._unit_price

    @property
    def total_price(self) -> Decimal:
        return to_money(self._unit_price * self._quantity)

    @property
    def booking_date(self) -> datetime:
        return self._booking_date

    @property
    def status(self) -> BookingStatus:
        return self._status

    @property
    def is_active(self) -> bool:
        return self._status == BookingStatus.CONFIRMED

    def cancel(self) -> None:
        if not self.is_active:
            raise BookingAlreadyCancelledError(self._id)
        self._status = BookingStatus.CANCELLED

    def change_quantity(self, new_quantity: int) -> int:
        """Ændrer antal billetter og returnerer differencen (positiv = flere billetter)."""
        if not self.is_active:
            raise BookingAlreadyCancelledError(self._id)
        self.validate_quantity(new_quantity)
        delta = new_quantity - self._quantity
        self._quantity = new_quantity
        return delta

    @staticmethod
    def validate_quantity(quantity: int) -> None:
        if quantity < 1 or quantity > MAX_TICKETS_PER_BOOKING:
            raise InvalidQuantityError(quantity, MAX_TICKETS_PER_BOOKING)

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
            f"Booking(id={self._id!r}, number={self._booking_number!r}, "
            f"event={self._assigned_event}, qty={self._quantity}, status={self._status})"
        )
