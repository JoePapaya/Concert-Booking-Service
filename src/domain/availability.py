"""
Et venue kan kun huse ét event ad gangen. Når et event oprettes eller flyttes, skal vi
derfor finde de events på samme venue, hvis tidsinterval overlapper det nye.

Kompleksitetsanalyse
--------------------
* `find_overlapping` (ét nyt interval mod n eksisterende): O(n) tid, O(k) plads,
  hvor k er antal konflikter. Hvert interval tjekkes præcis én gang med `TimeSlot.overlaps`
  (O(1)). I databasen erstattes den lineære scanning af en indekseret forespørgsel på
  (venue_id, start_time), så kun kandidater i tidsvinduet læses.
"""

from collections.abc import Iterable

from domain.value_objects import TimeSlot


def find_overlapping(candidate: TimeSlot, existing: Iterable[tuple[int, TimeSlot]]) -> list[int]:
    """Returnerer id'erne på de eksisterende intervaller, der overlapper."""
    return [item_id for item_id, slot in existing if candidate.overlaps(slot)]
