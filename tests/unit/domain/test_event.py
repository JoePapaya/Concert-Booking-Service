from datetime import timedelta

import pytest

from domain.entities.event import MAX_TITLE_LENGTH, Event
from domain.exceptions import (
    CapacityError,
    EmptyNameError,
    EventTitleTooLongError,
    InvalidTimeRangeError,
    SoldOutError,
)
from domain.value_objects import TicketPrice
from tests.helpers import future, make_event


def test_should_create_event_with_correct_attributes():
    start_time = future(days=30)
    event = Event(
        id=1,
        title="DJ Heartstring",
        description="Eurodance live i København",
        venue_id=10,
        start_time=start_time,
        end_time=start_time + timedelta(hours=4),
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
        Event(None, " ", "", 1, start, start + timedelta(hours=1), TicketPrice(1), 10)


def test_event_max_title_length():
    with pytest.raises(EventTitleTooLongError):
        start = future()
        Event(None, "N" * 201, "Rock", 1, start, start + timedelta(hours=1), TicketPrice(1), 20)


def test_event_precise_title_length():
    start = future()
    event = Event(None, "N" * 200, "Rock", 1, start, start + timedelta(hours=1), TicketPrice(1), 20)
    assert len(event.title) == MAX_TITLE_LENGTH


def test_end_time_must_be_after_start_time():
    start = future()
    with pytest.raises(InvalidTimeRangeError):
        Event(None, "Koncert", "", 1, start, start, TicketPrice(100), 10)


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
            event.start_time,
            event.end_time,
            event.ticket_price,
            capacity=5,
        )


def test_has_started():
    event = make_event(start=future(days=1))
    assert not event.has_started(future(days=0))
    assert event.has_started(future(days=2))
