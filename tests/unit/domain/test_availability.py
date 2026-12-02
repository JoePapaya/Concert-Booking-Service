import random
from datetime import UTC, datetime, timedelta
from itertools import combinations

from domain.availability import find_all_conflicts, find_overlapping
from domain.value_objects import TimeSlot

T0 = datetime(2027, 1, 1, tzinfo=UTC)


def slot(start_h: float, end_h: float) -> TimeSlot:
    return TimeSlot(T0 + timedelta(hours=start_h), T0 + timedelta(hours=end_h))


def test_find_overlapping_returns_conflicting_ids():
    existing = [(1, slot(0, 2)), (2, slot(2, 4)), (3, slot(5, 6))]
    assert find_overlapping(slot(1, 3), existing) == [1, 2]
    assert find_overlapping(slot(4, 5), existing) == []


def test_find_all_conflicts_sweep_line():
    slots = [(1, slot(0, 3)), (2, slot(1, 2)), (3, slot(2.5, 4)), (4, slot(4, 5))]
    conflicts = {frozenset(pair) for pair in find_all_conflicts(slots)}
    assert conflicts == {frozenset({1, 2}), frozenset({1, 3})}


def test_sweep_line_matches_naive_quadratic_algorithm():
    """Egenskabstest: O(n log n)-algoritmen giver samme resultat som den naive O(n^2)."""
    rng = random.Random(42)
    for _ in range(50):
        slots = []
        for i in range(30):
            start = rng.uniform(0, 100)
            slots.append((i, slot(start, start + rng.uniform(0.5, 10))))

        naive = {
            frozenset((a_id, b_id))
            for (a_id, a), (b_id, b) in combinations(slots, 2)
            if a.overlaps(b)
        }
        sweep = {frozenset(pair) for pair in find_all_conflicts(slots)}
        assert sweep == naive
