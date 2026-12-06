from datetime import timedelta
from decimal import Decimal

import pytest

from domain.booking_factory import BookingFactory
from domain.exceptions import EventAlreadyStartedError, SoldOutError
from domain.strategies.pris_beregner_strategi import (
    StandardPrisStrategi,
    TidligBookingRabatStrategi,
)
from domain.value_objects import BookingNumber, TicketQuantity
from tests.helpers import future, make_event


def test_factory_creates_booking_and_reserves_tickets():
    event = make_event(event_id=1, venue_id=3, capacity=10, price=200)
    booking = BookingFactory(StandardPrisStrategi()).create_booking(
        event, user_id=5, quantity=TicketQuantity(2)
    )

    assert booking.assigned_event == 1
    assert booking.assigned_user == 5
    assert booking.total_price == Decimal("400.00")
    assert booking.booking_number.value.startswith("BK-")
    assert event.tickets_sold == 2


def test_factory_uses_injected_pricing_strategy():
    event = make_event(event_id=1, price=500, start=future(days=30))
    booking = BookingFactory(TidligBookingRabatStrategi()).create_booking(
        event, 1, TicketQuantity(1)
    )
    assert booking.unit_price.amount == Decimal("400.00")


def test_cannot_book_event_that_has_started():
    event = make_event(event_id=1, start=future(days=1))
    factory = BookingFactory(StandardPrisStrategi(), clock=lambda: future(days=2))
    with pytest.raises(EventAlreadyStartedError):
        factory.create_booking(event, 1, TicketQuantity(1))


def test_no_capacity_booking():
    """Sikrer at man ikke kan booke hvis der ikke er flere billetter."""
    event = make_event(event_id=1, capacity=1)
    factory = BookingFactory(StandardPrisStrategi())
    factory.create_booking(event, user_id=1, quantity=TicketQuantity(1))
    with pytest.raises(SoldOutError):
        factory.create_booking(event, user_id=2, quantity=TicketQuantity(1))


def test_sold_out_does_not_change_tickets_sold():
    event = make_event(event_id=1, capacity=2)
    with pytest.raises(SoldOutError):
        BookingFactory(StandardPrisStrategi()).create_booking(event, 1, TicketQuantity(3))
    assert event.tickets_sold == 0


def test_factory_generates_valid_booking_number():
    event = make_event(event_id=1)
    booking = BookingFactory(StandardPrisStrategi()).create_booking(event, 1, TicketQuantity(1))
    assert isinstance(booking.booking_number, BookingNumber)


def test_booking_date_comes_from_clock():
    fixed_now = future(days=1)
    event = make_event(event_id=1, start=fixed_now + timedelta(days=5))
    booking = BookingFactory(StandardPrisStrategi(), clock=lambda: fixed_now).create_booking(
        event, 1, TicketQuantity(1)
    )
    assert booking.booking_date == fixed_now
