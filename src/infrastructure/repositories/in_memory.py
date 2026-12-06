"""In-memory implementeringer af repository-interfacene.

Bruges i unit- og API-tests (hurtige, ingen database) og demonstrerer, at domæne- og
applikationslaget er uafhængigt af den konkrete persistens (Liskov / Dependency Inversion).
"""

from datetime import datetime

from application.ports import RefreshTokenRecord, RefreshTokenRepository
from domain.entities.booking import Booking
from domain.entities.event import Event
from domain.entities.user import User
from domain.entities.venue import Venue
from domain.exceptions import (
    BookingNotFoundError,
    EventNotFoundError,
    UserNotFoundError,
    VenueNotFoundError,
)
from domain.repositories.booking_repository import BookingRepository
from domain.repositories.event_repository import EventRepository
from domain.repositories.user_repository import UserRepository
from domain.repositories.venue_repository import VenueRepository
from domain.value_objects import Email


def _assign_id(entity, new_id: int) -> None:
    # Simulerer databasens auto-increment. Kun infrastrukturen må sætte id'et.
    entity._id = new_id


class _Store[T]:
    def __init__(self):
        self.items: dict[int, T] = {}
        self._next_id = 1

    def add(self, entity: T) -> T:
        _assign_id(entity, self._next_id)
        self.items[self._next_id] = entity
        self._next_id += 1
        return entity

    def page(self, items: list[T], limit: int, offset: int) -> list[T]:
        return items[offset : offset + limit]


class InMemoryVenueRepository(VenueRepository):
    def __init__(self):
        self._store: _Store[Venue] = _Store()

    def get(self, venue_id: int) -> Venue:
        try:
            return self._store.items[venue_id]
        except KeyError:
            raise VenueNotFoundError(venue_id) from None

    def get_for_update(self, venue_id: int) -> Venue:
        return self.get(venue_id)

    def list(self, limit: int = 50, offset: int = 0) -> list[Venue]:
        return self._store.page(
            sorted(self._store.items.values(), key=lambda v: v.id), limit, offset
        )

    def add(self, venue: Venue) -> Venue:
        return self._store.add(venue)

    def update(self, venue: Venue) -> Venue:
        self.get(venue.id)
        self._store.items[venue.id] = venue
        return venue

    def delete(self, venue_id: int) -> None:
        self.get(venue_id)
        del self._store.items[venue_id]


class InMemoryEventRepository(EventRepository):
    def __init__(self):
        self._store: _Store[Event] = _Store()

    def get(self, event_id: int) -> Event:
        try:
            return self._store.items[event_id]
        except KeyError:
            raise EventNotFoundError(event_id) from None

    def get_for_update(self, event_id: int) -> Event:
        return self.get(event_id)

    def list(
        self,
        limit: int = 50,
        offset: int = 0,
        venue_id: int | None = None,
        starts_after: datetime | None = None,
    ) -> list[Event]:
        events = sorted(self._store.items.values(), key=lambda e: (e.start_time, e.id))
        if venue_id is not None:
            events = [e for e in events if e.venue_id == venue_id]
        if starts_after is not None:
            events = [e for e in events if e.start_time >= starts_after]
        return self._store.page(events, limit, offset)

    def find_in_window(
        self, venue_id: int, start: datetime, end: datetime, exclude_id: int | None = None
    ) -> list[Event]:
        return [
            e
            for e in self._store.items.values()
            if e.venue_id == venue_id
            and e.id != exclude_id
            and e.start_time < end
            and e.end_time > start
        ]

    def exists_for_venue(self, venue_id: int) -> bool:
        return any(e.venue_id == venue_id for e in self._store.items.values())

    def max_capacity_for_venue(self, venue_id: int) -> int:
        return max(
            (e.capacity for e in self._store.items.values() if e.venue_id == venue_id),
            default=0,
        )

    def add(self, event: Event) -> Event:
        return self._store.add(event)

    def update(self, event: Event) -> Event:
        self.get(event.id)
        self._store.items[event.id] = event
        return event

    def delete(self, event_id: int) -> None:
        self.get(event_id)
        del self._store.items[event_id]


class InMemoryBookingRepository(BookingRepository):
    def __init__(self):
        self._store: _Store[Booking] = _Store()

    def get(self, booking_id: int) -> Booking:
        try:
            return self._store.items[booking_id]
        except KeyError:
            raise BookingNotFoundError(booking_id) from None

    def list(self, limit: int = 50, offset: int = 0, user_id: int | None = None) -> list[Booking]:
        bookings = sorted(self._store.items.values(), key=lambda b: b.id)
        if user_id is not None:
            bookings = [b for b in bookings if b.assigned_user == user_id]
        return self._store.page(bookings, limit, offset)

    def find_active(self, user_id: int, event_id: int) -> Booking | None:
        for booking in self._store.items.values():
            if (
                booking.assigned_user == user_id
                and booking.assigned_event == event_id
                and booking.is_active
            ):
                return booking
        return None

    def has_active_for_event(self, event_id: int) -> bool:
        return any(b.assigned_event == event_id and b.is_active for b in self._store.items.values())

    def add(self, booking: Booking) -> Booking:
        return self._store.add(booking)

    def update(self, booking: Booking) -> Booking:
        self.get(booking.id)
        self._store.items[booking.id] = booking
        return booking


class InMemoryUserRepository(UserRepository):
    def __init__(self):
        self._store: _Store[User] = _Store()

    def get(self, user_id: int) -> User:
        try:
            return self._store.items[user_id]
        except KeyError:
            raise UserNotFoundError(user_id) from None

    def get_by_email(self, email: str) -> User | None:
        normalized = Email.normalize(email)
        return next((u for u in self._store.items.values() if u.email.value == normalized), None)

    def list(self, limit: int = 50, offset: int = 0) -> list[User]:
        return self._store.page(
            sorted(self._store.items.values(), key=lambda u: u.id), limit, offset
        )

    def add(self, user: User) -> User:
        return self._store.add(user)

    def update(self, user: User) -> User:
        self.get(user.id)
        self._store.items[user.id] = user
        return user


class InMemoryRefreshTokenRepository(RefreshTokenRepository):
    def __init__(self):
        self.records: dict[str, RefreshTokenRecord] = {}

    def add(self, record: RefreshTokenRecord) -> None:
        self.records[record.jti] = record

    def get(self, jti: str) -> RefreshTokenRecord | None:
        return self.records.get(jti)

    def revoke(self, jti: str) -> None:
        if jti in self.records:
            self.records[jti].revoked = True

    def revoke_all_for_user(self, user_id: int) -> None:
        for record in self.records.values():
            if record.user_id == user_id:
                record.revoked = True
