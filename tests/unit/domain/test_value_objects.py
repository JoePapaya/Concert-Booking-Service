from dataclasses import FrozenInstanceError
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from domain.exceptions import InvalidPriceError, InvalidTimeRangeError
from domain.value_objects import TicketPrice, TimeSlot

T0 = datetime(2027, 6, 1, 20, 0, tzinfo=UTC)


def slot(start_h: float, end_h: float) -> TimeSlot:
    return TimeSlot(T0 + timedelta(hours=start_h), T0 + timedelta(hours=end_h))


def test_ticket_price_is_immutable():
    price = TicketPrice(100)
    with pytest.raises(FrozenInstanceError):
        price.amount = Decimal(1)


def test_ticket_price_cannot_be_negative():
    with pytest.raises(InvalidPriceError):
        TicketPrice(-1)


def test_ticket_price_uses_exact_decimal_arithmetic():
    # 0.1 + 0.2 er ikke 0.3 med float - men det er det med Decimal.
    assert TicketPrice(0.1).amount + TicketPrice(0.2).amount == Decimal("0.30")


def test_value_objects_have_structural_equality():
    assert TicketPrice(100) == TicketPrice(Decimal("100.00"))
    assert TicketPrice(100) != TicketPrice(100, currency="EUR")


def test_time_slot_requires_end_after_start():
    with pytest.raises(InvalidTimeRangeError):
        slot(2, 1)


def test_naive_datetimes_are_interpreted_as_utc():
    naive = TimeSlot(datetime(2027, 1, 1, 10), datetime(2027, 1, 1, 12))
    assert naive.start.tzinfo == UTC


@pytest.mark.parametrize(
    ("a", "b", "expected"),
    [
        ((0, 3), (1, 2), True),  # b inde i a
        ((0, 3), (2, 5), True),  # delvist overlap
        ((0, 3), (3, 5), False),  # rører kun hinanden (halvåbent interval)
        ((0, 3), (4, 5), False),  # helt adskilt
        ((2, 5), (0, 3), True),  # symmetrisk
    ],
)
def test_time_slot_overlap(a, b, expected):
    assert slot(*a).overlaps(slot(*b)) is expected
    assert slot(*b).overlaps(slot(*a)) is expected
