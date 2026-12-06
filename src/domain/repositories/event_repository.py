from abc import ABC, abstractmethod
from datetime import datetime

from domain.entities.event import Event


class EventRepository(ABC):
    @abstractmethod
    def get(self, event_id: int) -> Event:
        """Returnerer event eller kaster EventNotFoundError."""

    @abstractmethod
    def get_for_update(self, event_id: int) -> Event:
        """Som `get`, men låser rækken til transaktionen er slut (SELECT ... FOR UPDATE).

        Bruges ved booking, så to samtidige requests ikke kan sælge den samme billet.
        """

    @abstractmethod
    def list(
        self,
        limit: int = 50,
        offset: int = 0,
        venue_id: int | None = None,
        starts_after: datetime | None = None,
    ) -> list[Event]: ...

    @abstractmethod
    def find_in_window(
        self, venue_id: int, start: datetime, end: datetime, exclude_id: int | None = None
    ) -> list[Event]:
        """Events på venue'et hvis interval overlapper [start, end)."""

    @abstractmethod
    def exists_for_venue(self, venue_id: int) -> bool: ...

    @abstractmethod
    def max_capacity_for_venue(self, venue_id: int) -> int:
        """Kapaciteten på venue'ets største event (0 hvis der ingen events er)."""

    @abstractmethod
    def add(self, event: Event) -> Event: ...

    @abstractmethod
    def update(self, event: Event) -> Event: ...

    @abstractmethod
    def delete(self, event_id: int) -> None: ...
