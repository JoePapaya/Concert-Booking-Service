from datetime import UTC, datetime
from decimal import Decimal

import pytest

from domain.entities.booking import MAX_TICKETS_PER_BOOKING, Booking
from domain.enums import BookingStatus
from domain.exceptions import BookingAlreadyCancelledError, InvalidQuantityError


def make_booking(quantity: int = 2, unit_price: str = "250.00") -> Booking:
    return Booking(
        id=1,
        booking_number="BK-0001",
        assigned_event=1,
        assigned_user=1,
        quantity=quantity,
        unit_price=Decimal(unit_price),
        booking_date=datetime.now(UTC),
    )


def test_total_price_is_unit_price_times_quantity():
    assert make_booking(quantity=3, unit_price="199.95").total_price == Decimal("599.85")


@pytest.mark.parametrize("quantity", [0, -1, MAX_TICKETS_PER_BOOKING + 1])
def test_invalid_quantity_is_rejected(quantity):
    with pytest.raises(InvalidQuantityError):
        make_booking(quantity=quantity)


def test_cancel_sets_status_and_cannot_be_repeated():
    booking = make_booking()
    booking.cancel()
    assert booking.status == BookingStatus.CANCELLED
    assert not booking.is_active
    with pytest.raises(BookingAlreadyCancelledError):
        booking.cancel()


def test_change_quantity_returns_delta():
    booking = make_booking(quantity=2)
    assert booking.change_quantity(5) == 3
    assert booking.change_quantity(1) == -4
    assert booking.quantity == 1


def test_cannot_change_quantity_on_cancelled_booking():
    booking = make_booking()
    booking.cancel()
    with pytest.raises(BookingAlreadyCancelledError):
        booking.change_quantity(3)
