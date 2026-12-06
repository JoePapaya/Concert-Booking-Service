from datetime import UTC, datetime, timedelta

from domain.availability import find_overlapping
from domain.value_objects import TimeSlot

T0 = datetime(2027, 1, 1, tzinfo=UTC)


def slot(start_h: float, end_h: float) -> TimeSlot:
    return TimeSlot(T0 + timedelta(hours=start_h), T0 + timedelta(hours=end_h))


def test_find_overlapping_returns_conflicting_ids():
    existing = [(1, slot(0, 2)), (2, slot(2, 4)), (3, slot(5, 6))]
    assert find_overlapping(slot(1, 3), existing) == [1, 2]
    assert find_overlapping(slot(4, 5), existing) == []
