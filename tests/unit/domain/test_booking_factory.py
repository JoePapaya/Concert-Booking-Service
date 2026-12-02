from datetime import timedelta
from decimal import Decimal

import pytest

from domain.booking_factory import BookingFactory
from domain.exceptions import EventAlreadyStartedError, InvalidQuantityError, SoldOutError
from domain.strategies.pris_beregner_strategi import (
    StandardPrisStrategi,
    TidligBookingRabatStrategi,
)
from tests.helpers import future, make_event


def test_factory_creates_booking_and_reserves_tickets():
    event = make_event(event_id=1, venue_id=3, capacity=10, price=200)
    booking = BookingFactory(StandardPrisStrategi()).create_booking(event, user_id=5, quantity=2)

    assert booking.assigned_event == 1
    assert booking.assigned_user == 5
    assert booking.total_price == Decimal("400.00")
    assert booking.booking_number.startswith("BK-")
    assert event.tickets_sold == 2


def test_factory_uses_injected_pricing_strategy():
    event = make_event(event_id=1, price=500, start=future(days=30))
    booking = BookingFactory(TidligBookingRabatStrategi()).create_booking(event, 1, 1)
    assert booking.unit_price == Decimal("400.00")


def test_cannot_book_event_that_has_started():
    event = make_event(event_id=1, start=future(days=1))
    factory = BookingFactory(StandardPrisStrategi(), clock=lambda: future(days=2))
    with pytest.raises(EventAlreadyStartedError):
        factory.create_booking(event, 1, 1)


def test_no_capacity_booking():
    """Sikrer at man ikke kan booke hvis der ikke er flere billetter."""
    event = make_event(event_id=1, capacity=1)
    factory = BookingFactory(StandardPrisStrategi())
    factory.create_booking(event, user_id=1, quantity=1)
    with pytest.raises(SoldOutError):
        factory.create_booking(event, user_id=2, quantity=1)


def test_invalid_quantity_does_not_reserve_tickets():
    event = make_event(event_id=1, capacity=100)
    with pytest.raises(InvalidQuantityError):
        BookingFactory(StandardPrisStrategi()).create_booking(event, 1, 0)
    assert event.tickets_sold == 0


def test_booking_numbers_are_unique():
    numbers = {BookingFactory.generate_booking_number() for _ in range(1000)}
    assert len(numbers) == 1000


def test_booking_date_comes_from_clock():
    fixed_now = future(days=1)
    event = make_event(event_id=1, start=fixed_now + timedelta(days=5))
    booking = BookingFactory(StandardPrisStrategi(), clock=lambda: fixed_now).create_booking(
        event, 1, 1
    )
    assert booking.booking_date == fixed_now
