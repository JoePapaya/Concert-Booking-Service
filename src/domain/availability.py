"""Algoritmer til tilgængeligheds-/konflikttjek for venues.

Et venue kan kun huse ét event ad gangen. Når et event oprettes eller flyttes, skal vi
derfor finde de events på samme venue, hvis tidsinterval overlapper det nye.

Kompleksitetsanalyse
--------------------
* `find_overlapping` (ét nyt interval mod n eksisterende): O(n) tid, O(k) plads,
  hvor k er antal konflikter. Hvert interval tjekkes præcis én gang med `TimeSlot.overlaps`
  (O(1)). I databasen erstattes den lineære scanning af en indekseret forespørgsel på
  (venue_id, start_time), så kun kandidater i tidsvinduet læses.

* `find_all_conflicts` (alle par af overlappende intervaller blandt n): "sweep line".
  Naivt er det O(n^2) (alle par sammenlignes). Ved at sortere på starttid O(n log n) og
  holde en min-heap over sluttider for "aktive" intervaller, behøver vi kun sammenligne
  et interval med de intervaller der stadig er i gang. Samlet: O(n log n + k).
"""

import heapq
from collections.abc import Iterable

from domain.value_objects import TimeSlot


def find_overlapping(candidate: TimeSlot, existing: Iterable[tuple[int, TimeSlot]]) -> list[int]:
    """Returnerer id'erne på de eksisterende intervaller, der overlapper `candidate`."""
    return [item_id for item_id, slot in existing if candidate.overlaps(slot)]


def find_all_conflicts(slots: Iterable[tuple[int, TimeSlot]]) -> list[tuple[int, int]]:
    """Finder alle par (a, b) af overlappende intervaller med en sweep-line-algoritme."""
    ordered = sorted(slots, key=lambda item: item[1].start)  # O(n log n)
    active: list[tuple] = []  # min-heap af (end, id)
    conflicts: list[tuple[int, int]] = []

    for item_id, slot in ordered:
        # Fjern intervaller der er slut før det nye starter (halvåbne intervaller).
        while active and active[0][0] <= slot.start:
            heapq.heappop(active)
        # Alle tilbageværende aktive intervaller overlapper det nuværende.
        conflicts.extend((other_id, item_id) for _, other_id in active)
        heapq.heappush(active, (slot.end, item_id))

    return conflicts
