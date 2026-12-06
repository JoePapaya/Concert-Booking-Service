from dataclasses import dataclass
from datetime import datetime, timedelta

from domain.clock import ensure_utc
from domain.exceptions import InvalidTimeRangeError


@dataclass(frozen=True)
class TimeSlot:
    """Et halvåbent tidsinterval [start, end)."""

    start: datetime
    end: datetime

    def __post_init__(self):
        start = ensure_utc(self.start)
        end = ensure_utc(self.end)
        if end <= start:
            raise InvalidTimeRangeError(start, end)
        object.__setattr__(self, "start", start)
        object.__setattr__(self, "end", end)

    @property
    def duration(self) -> timedelta:
        return self.end - self.start

    def overlaps(self, other: TimeSlot) -> bool:
        """To halvåbne intervaller [a, b) og [c, d) overlapper hvis a < d og c < b.

        Et event der slutter kl. 22:00 overlapper derfor IKKE et event der starter kl. 22:00.
        Kompleksitet: O(1).
        """
        return self.start < other.end and other.start < self.end
