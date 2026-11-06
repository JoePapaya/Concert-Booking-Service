from abc import ABC, abstractmethod
from ..venue import Venue

class VenueRepository(ABC):
    @abstractmethod
    def find_venue (self, venue_id : int) -> Venue:
        pass
    @abstractmethod
    def save_venue (self, venue_id : Venue) -> Venue:
        pass
    @abstractmethod
    def delete_venue (self, venue_id: int) -> None:
        pass
    

    