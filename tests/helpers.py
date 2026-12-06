"""Fælles test-hjælpere (builders) til at oprette domæneobjekter med fornuftige defaults."""

from datetime import UTC, datetime, timedelta

from domain.entities.event import Event
from domain.entities.venue import Venue
from domain.value_objects import TicketPrice, TimeSlot

DEFAULT_PASSWORD = "Hemmelig-kode-123"


def future(days: float = 30, hours: float = 0) -> datetime:
    return datetime.now(UTC) + timedelta(days=days, hours=hours)


def make_venue(capacity: int = 100, name: str = "Vega", venue_id: int | None = None) -> Venue:
    return Venue(id=venue_id, name=name, address="Enghavevej 40", capacity=capacity)


def make_event(
    venue_id: int = 1,
    capacity: int = 100,
    price: float = 500,
    start: datetime | None = None,
    duration_hours: float = 3,
    organizer_id: int | None = None,
    event_id: int | None = None,
    tickets_sold: int = 0,
) -> Event:
    start = start or future(days=30)
    return Event(
        id=event_id,
        title="Koncert",
        description="En god aften",
        venue_id=venue_id,
        time_slot=TimeSlot(start, start + timedelta(hours=duration_hours)),
        ticket_price=TicketPrice(price),
        capacity=capacity,
        organizer_id=organizer_id,
        tickets_sold=tickets_sold,
    )


def event_payload(venue_id: int, start: datetime | None = None, hours: float = 3, **overrides):
    start = start or future(days=30)
    payload = {
        "title": "Rockkoncert",
        "description": "Stor aften",
        "venue_id": venue_id,
        "start_time": start.isoformat(),
        "end_time": (start + timedelta(hours=hours)).isoformat(),
        "ticket_price": 400,
    }
    payload.update(overrides)
    return payload
