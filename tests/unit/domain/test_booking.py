from datetime import UTC, datetime
from decimal import Decimal

import pytest

from domain.entities.booking import Booking
from domain.enums import BookingStatus
from domain.exceptions import BookingAlreadyCancelledError, EventAlreadyStartedError, SoldOutError
from domain.value_objects import BookingNumber, TicketPrice, TicketQuantity
from tests.helpers import future, make_event

BEFORE_START = future(days=1)
AFTER_START = future(days=60)


@pytest.fixture
def event():
    """Event med id 1, der starter om 30 dage, 10 pladser og 2 allerede solgte."""
    return make_event(event_id=1, capacity=10, tickets_sold=2, start=future(days=30))


def make_booking(quantity: int = 2, unit_price: str = "250.00") -> Booking:
    return Booking(
        id=1,
        booking_number=BookingNumber("BK-0001"),
        assigned_event=1,
        assigned_user=1,
        quantity=TicketQuantity(quantity),
        unit_price=TicketPrice(Decimal(unit_price)),
        booking_date=datetime.now(UTC),
    )


def test_total_price_is_unit_price_times_quantity():
    assert make_booking(quantity=3, unit_price="199.95").total_price == Decimal("599.85")


# --- cancel ---------------------------------------------------------------------
def test_cancel_sets_status_and_releases_tickets(event):
    booking = make_booking(quantity=2)
    booking.cancel(event, BEFORE_START)
    assert booking.status == BookingStatus.CANCELLED
    assert not booking.is_active
    assert event.tickets_sold == 0


def test_cannot_cancel_twice(event):
    booking = make_booking()
    booking.cancel(event, BEFORE_START)
    with pytest.raises(BookingAlreadyCancelledError):
        booking.cancel(event, BEFORE_START)
    assert event.tickets_sold == 0  # billetterne frigives kun én gang


def test_cannot_cancel_after_event_started(event):
    booking = make_booking()
    with pytest.raises(EventAlreadyStartedError):
        booking.cancel(event, AFTER_START)
    assert booking.is_active
    assert event.tickets_sold == 2


def test_cancel_after_start_is_allowed_when_permitted(event):
    booking = make_booking()
    booking.cancel(event, AFTER_START, allow_after_start=True)
    assert booking.status == BookingStatus.CANCELLED


# --- change_quantity --------------------------------------------------------------
def test_increasing_quantity_reserves_the_difference(event):
    booking = make_booking(quantity=2)
    booking.change_quantity(TicketQuantity(5), event, BEFORE_START)
    assert booking.quantity == TicketQuantity(5)
    assert event.tickets_sold == 5


def test_decreasing_quantity_releases_the_difference(event):
    booking = make_booking(quantity=2)
    booking.change_quantity(TicketQuantity(1), event, BEFORE_START)
    assert booking.quantity.value == 1
    assert event.tickets_sold == 1


def test_sold_out_leaves_booking_and_event_unchanged():
    small_event = make_event(event_id=1, capacity=5, tickets_sold=2, start=future(days=30))
    booking = make_booking(quantity=2)
    with pytest.raises(SoldOutError):
        # 2 -> 6 kræver 4 ekstra, men der er kun 3 ledige
        booking.change_quantity(TicketQuantity(6), small_event, BEFORE_START)
    assert booking.quantity.value == 2
    assert small_event.tickets_sold == 2


def test_cannot_change_quantity_after_event_started(event):
    booking = make_booking()
    with pytest.raises(EventAlreadyStartedError):
        booking.change_quantity(TicketQuantity(3), event, AFTER_START)
    assert event.tickets_sold == 2


def test_cannot_change_quantity_on_cancelled_booking(event):
    booking = make_booking()
    booking.cancel(event, BEFORE_START)
    with pytest.raises(BookingAlreadyCancelledError):
        booking.change_quantity(TicketQuantity(3), event, BEFORE_START)
    assert event.tickets_sold == 0  # intet blev reserveret


def test_rejects_event_the_booking_does_not_belong_to():
    other_event = make_event(event_id=99)
    with pytest.raises(ValueError):
        make_booking().change_quantity(TicketQuantity(3), other_event, BEFORE_START)
