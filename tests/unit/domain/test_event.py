from datetime import timedelta

import pytest

from domain.entities.event import MAX_TITLE_LENGTH, Event
from domain.exceptions import (
    CapacityError,
    EmptyNameError,
    EventTitleTooLongError,
    PastDateError,
    SoldOutError,
)
from domain.value_objects import TicketPrice, TimeSlot
from tests.helpers import future, make_event


def test_should_create_event_with_correct_attributes():
    start_time = future(days=30)
    event = Event(
        id=1,
        title="DJ Heartstring",
        description="Eurodance live i København",
        venue_id=10,
        time_slot=TimeSlot(start_time, start_time + timedelta(hours=4)),
        ticket_price=TicketPrice(250),
        capacity=500,
    )

    assert event.id == 1
    assert event.title == "DJ Heartstring"
    assert event.venue_id == 10
    assert event.start_time == start_time
    assert event.ticket_price == TicketPrice(250)
    assert event.available_tickets == 500
    assert event.tickets_sold == 0


def test_event_requires_title():
    with pytest.raises(EmptyNameError):
        start = future()
        Event(None, " ", "", 1, TimeSlot(start, start + timedelta(hours=1)), TicketPrice(1), 10)


def test_event_max_title_length():
    with pytest.raises(EventTitleTooLongError):
        start = future()
        Event(
            None,
            "N" * 201,
            "Rock",
            1,
            TimeSlot(start, start + timedelta(hours=1)),
            TicketPrice(1),
            20,
        )


def test_event_precise_title_length():
    start = future()
    event = Event(
        None, "N" * 200, "Rock", 1, TimeSlot(start, start + timedelta(hours=1)), TicketPrice(1), 20
    )
    assert len(event.title) == MAX_TITLE_LENGTH


def test_reserve_tickets_reduces_availability():
    event = make_event(capacity=10)
    event.reserve_tickets(3)
    assert event.tickets_sold == 3
    assert event.available_tickets == 7


def test_cannot_reserve_more_tickets_than_available():
    event = make_event(capacity=2, event_id=7)
    event.reserve_tickets(2)
    with pytest.raises(SoldOutError) as exc_info:
        event.reserve_tickets(1)
    assert exc_info.value.available == 0
    assert event.tickets_sold == 2  # uændret


def test_release_tickets_never_goes_below_zero():
    event = make_event(capacity=10)
    event.reserve_tickets(2)
    event.release_tickets(5)
    assert event.tickets_sold == 0


def test_capacity_cannot_be_reduced_below_tickets_sold():
    event = make_event(capacity=10)
    event.reserve_tickets(8)
    with pytest.raises(CapacityError):
        event.update(
            event.title,
            event.description,
            event.venue_id,
            event.time_slot,
            event.ticket_price,
            capacity=5,
            now=future(days=0),
        )


def test_has_started():
    event = make_event(start=future(days=1))
    assert not event.has_started(future(days=0))
    assert event.has_started(future(days=2))


# --- Nye events og flytning må ikke ligge i fortiden ---------------------------------
def _create(start):
    return Event.create(
        title="Koncert",
        description="",
        venue_id=1,
        time_slot=TimeSlot(start, start + timedelta(hours=2)),
        ticket_price=TicketPrice(100),
        capacity=10,
        organizer_id=1,
        now=future(days=0),
    )


def test_create_rejects_event_in_the_past():
    with pytest.raises(PastDateError):
        _create(future(days=-1))


def test_create_accepts_future_event():
    event = _create(future(days=10))
    assert event.id is None
    assert event.organizer_id == 1


def test_constructor_still_allows_past_events_loaded_from_storage():
    event = make_event(start=future(days=-10))
    assert event.has_started(future(days=0))


def _update_start(event, new_start, now):
    event.update(
        event.title,
        event.description,
        event.venue_id,
        TimeSlot(new_start, new_start + timedelta(hours=2)),
        event.ticket_price,
        event.capacity,
        now=now,
    )


def test_update_cannot_move_event_into_the_past():
    event = make_event(start=future(days=10))
    with pytest.raises(PastDateError):
        _update_start(event, future(days=-1), now=future(days=0))


def test_update_of_started_event_is_allowed_if_start_is_unchanged():
    event = make_event(start=future(days=-1))
    event.update(
        "Ny titel",
        event.description,
        event.venue_id,
        event.time_slot,
        event.ticket_price,
        event.capacity,
        now=future(days=0),
    )
    assert event.title == "Ny titel"
