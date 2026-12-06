from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from application.authorization import require_event_manager, require_role
from application.unit_of_work import UnitOfWork
from domain.availability import find_overlapping
from domain.clock import Clock, ensure_utc, utc_now
from domain.entities.event import Event
from domain.entities.user import User
from domain.entities.venue import Venue
from domain.enums import UserRole
from domain.exceptions import (
    CapacityError,
    EventHasBookingsError,
    PastDateError,
    VenueUnavailableError,
)
from domain.value_objects import TicketPrice, TimeSlot


@dataclass(frozen=True)
class EventData:
    """Input til oprettelse/opdatering af et event (Command-objekt)."""

    title: str
    description: str
    venue_id: int
    start_time: datetime
    end_time: datetime
    ticket_price: Decimal | float
    capacity: int | None = None  # None = brug venue'ets kapacitet


def _check_venue_capacity(venue: Venue, capacity: int) -> None:
    if capacity > venue.capacity:
        raise CapacityError(
            capacity,
            f"Eventets kapacitet ({capacity}) overstiger venue'ets kapacitet ({venue.capacity})",
        )


def _check_no_overlap(
    uow: UnitOfWork, venue_id: int, slot: TimeSlot, exclude_id: int | None = None
) -> None:
    """Ingen dobbeltbooking af et venue: to events må ikke overlappe i tid.

    Databasen leverer kandidaterne via et indekseret opslag; domænefunktionen
    `find_overlapping` træffer den endelige afgørelse (O(k) for k kandidater).
    """
    candidates = uow.events.find_in_window(venue_id, slot.start, slot.end, exclude_id)
    conflicts = find_overlapping(slot, ((e.id, e.time_slot) for e in candidates))
    if conflicts:
        raise VenueUnavailableError(venue_id, conflicts)


class CreateEventUseCase:
    def __init__(self, uow: UnitOfWork, clock: Clock = utc_now):
        self.uow = uow
        self.clock = clock

    def execute(self, actor: User, data: EventData) -> Event:
        require_role(actor, UserRole.ORGANIZER, UserRole.ADMIN)
        start = ensure_utc(data.start_time)
        if start <= self.clock():
            raise PastDateError(start)

        with self.uow:
            # Lås venue'et (404 hvis det ikke findes): samtidige oprettelser af events på
            # samme venue serialiseres, så overlap-tjekket ikke kan omgås af et race.
            venue = self.uow.venues.get_for_update(data.venue_id)
            capacity = data.capacity if data.capacity is not None else venue.capacity
            _check_venue_capacity(venue, capacity)

            event = Event(
                id=None,
                title=data.title,
                description=data.description,
                venue_id=venue.id,
                start_time=start,
                end_time=data.end_time,
                ticket_price=TicketPrice(data.ticket_price),
                capacity=capacity,
                organizer_id=actor.id,
            )
            _check_no_overlap(self.uow, venue.id, event.time_slot)

            event = self.uow.events.add(event)
            self.uow.commit()
            return event


class UpdateEventUseCase:
    def __init__(self, uow: UnitOfWork, clock: Clock = utc_now):
        self.uow = uow
        self.clock = clock

    def execute(self, actor: User, event_id: int, data: EventData) -> Event:
        with self.uow:
            event = self.uow.events.get_for_update(event_id)
            require_event_manager(actor, event)

            start = ensure_utc(data.start_time)
            if start != event.start_time and start <= self.clock():
                raise PastDateError(start)

            venue = self.uow.venues.get_for_update(data.venue_id)
            capacity = data.capacity if data.capacity is not None else event.capacity
            _check_venue_capacity(venue, capacity)

            event.update(
                title=data.title,
                description=data.description,
                venue_id=venue.id,
                start_time=start,
                end_time=data.end_time,
                ticket_price=TicketPrice(data.ticket_price),
                capacity=capacity,
            )
            _check_no_overlap(self.uow, venue.id, event.time_slot, exclude_id=event.id)

            self.uow.events.update(event)
            self.uow.commit()
            return event


class DeleteEventUseCase:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def execute(self, actor: User, event_id: int) -> None:
        with self.uow:
            event = self.uow.events.get(event_id)
            require_event_manager(actor, event)
            if self.uow.bookings.has_active_for_event(event_id):
                raise EventHasBookingsError(event_id)
            self.uow.events.delete(event_id)
            self.uow.commit()


class GetEventUseCase:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def execute(self, event_id: int) -> Event:
        with self.uow:
            return self.uow.events.get(event_id)


class ListEventsUseCase:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def execute(
        self,
        limit: int = 50,
        offset: int = 0,
        venue_id: int | None = None,
        starts_after: datetime | None = None,
    ) -> list[Event]:
        with self.uow:
            return self.uow.events.list(
                limit=limit,
                offset=offset,
                venue_id=venue_id,
                starts_after=ensure_utc(starts_after) if starts_after else None,
            )
