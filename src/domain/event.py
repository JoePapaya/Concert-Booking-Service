from datetime import datetime

from domain.exceptions import CapacityError, EmptyNameError, SoldOutError, EventTitleTooLongError
from domain.value_objects import TicketPrice, TimeSlot


class Event:
    """Entitet (og aggregate root for billetbeholdningen).

    Eventet ejer invarianten `0 <= tickets_sold <= capacity`. Al ændring af antal solgte
    billetter skal derfor ske gennem `reserve_tickets` / `release_tickets`.
    """

    def __init__(
        self,
        id: int | None,
        title: str,
        description: str,
        venue_id: int,
        start_time: datetime,
        end_time: datetime,
        ticket_price: TicketPrice,
        capacity: int,
        organizer_id: int | None = None,
        tickets_sold: int = 0,
    ):
        self._id = id
        self._organizer_id = organizer_id
        self._tickets_sold = 0
        self._validate_and_set(
            title, description, venue_id, start_time, end_time, ticket_price, capacity
        )
        if tickets_sold < 0 or tickets_sold > capacity:
            raise CapacityError(capacity, f"Antal solgte billetter ({tickets_sold}) er ugyldigt")
        self._tickets_sold = tickets_sold

    # --- Properties -------------------------------------------------------------
    @property
    def id(self) -> int | None:
        return self._id

    @property
    def title(self) -> str:
        return self._title

    @property
    def description(self) -> str:
        return self._description

    @property
    def venue_id(self) -> int:
        return self._venue_id

    @property
    def organizer_id(self) -> int | None:
        return self._organizer_id

    @property
    def time_slot(self) -> TimeSlot:
        return self._time_slot

    @property
    def start_time(self) -> datetime:
        return self._time_slot.start

    @property
    def end_time(self) -> datetime:
        return self._time_slot.end

    @property
    def ticket_price(self) -> TicketPrice:
        return self._ticket_price

    @property
    def capacity(self) -> int:
        return self._capacity

    @property
    def tickets_sold(self) -> int:
        return self._tickets_sold

    @property
    def available_tickets(self) -> int:
        return self._capacity - self._tickets_sold

    # --- Adfærd -----------------------------------------------------------------
    def has_started(self, now: datetime) -> bool:
        return now >= self.start_time

    def reserve_tickets(self, quantity: int) -> None:
        if quantity > self.available_tickets:
            raise SoldOutError(self._id, quantity, self.available_tickets)
        self._tickets_sold += quantity

    def release_tickets(self, quantity: int) -> None:
        self._tickets_sold = max(0, self._tickets_sold - quantity)

    def update(
        self,
        title: str,
        description: str,
        venue_id: int,
        start_time: datetime,
        end_time: datetime,
        ticket_price: TicketPrice,
        capacity: int,
    ) -> None:
        if capacity < self._tickets_sold:
            raise CapacityError(
                capacity,
                f"Kapaciteten ({capacity}) kan ikke være lavere end antal solgte "
                f"billetter ({self._tickets_sold})",
            )
        self._validate_and_set(
            title, description, venue_id, start_time, end_time, ticket_price, capacity
        )

    def _validate_and_set(
        self,
        title: str,
        description: str,
        venue_id: int,
        start_time: datetime,
        end_time: datetime,
        ticket_price: TicketPrice,
        capacity: int,
    ) -> None:
        if not title or title.strip() == "":
            raise EmptyNameError(title)
        # if len.title > 200:
        #     raise EventTitleTooLongError(title)
        if capacity < 1:
            raise CapacityError(capacity)
        time_slot = TimeSlot(start_time, end_time)  # validerer start < slut

        self._title = title.strip()
        self._description = description
        self._venue_id = venue_id
        self._time_slot = time_slot
        self._ticket_price = ticket_price
        self._capacity = capacity

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Event):
            return NotImplemented
        if self._id is None or other._id is None:
            return self is other
        return self._id == other._id

    def __hash__(self) -> int:
        return hash(("Event", self._id)) if self._id is not None else id(self)

    def __repr__(self) -> str:
        return f"Event(id={self._id!r}, title={self._title!r}, venue_id={self._venue_id})"
