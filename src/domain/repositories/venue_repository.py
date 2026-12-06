from abc import ABC, abstractmethod

from domain.entities.venue import Venue


class VenueRepository(ABC):
    """Repository-interface (port). Domænet definerer kontrakten - infrastrukturen
    leverer implementeringen (in-memory eller PostgreSQL). Dependency Inversion."""

    @abstractmethod
    def get(self, venue_id: int) -> Venue:
        """Returnerer venue eller kaster VenueNotFoundError."""

    @abstractmethod
    def get_for_update(self, venue_id: int) -> Venue:
        """Som `get`, men låser rækken til transaktionen slutter. Bruges når events
        oprettes/flyttes, så to samtidige requests ikke kan dobbeltbooke venue'et."""

    @abstractmethod
    def list(self, limit: int = 50, offset: int = 0) -> list[Venue]: ...

    @abstractmethod
    def add(self, venue: Venue) -> Venue:
        """Persisterer et nyt venue og returnerer det med tildelt id."""

    @abstractmethod
    def update(self, venue: Venue) -> Venue: ...

    @abstractmethod
    def delete(self, venue_id: int) -> None: ...
