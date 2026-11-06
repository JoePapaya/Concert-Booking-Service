from domain.repositories.venue_repository import VenueRepository
from src.domain.exceptions import VenueNotFoundError
from src.domain.venue import Venue

class ListVenueRepository(VenueRepository):
    def __init__(self):
        self.venue_liste = []

    def find_venue(self, venue_id : int) -> Venue:

        for venue in self.venue_liste:
            if venue.id == venue_id:
                return venue
        else:
            raise VenueNotFoundError(venue_id)



    def save_venue(self, venue : Venue) -> Venue:
        if venue not in self.venue_liste:
            self.venue_liste.append(venue)
        return venue


    
    def delete_venue(self, venue_id: int) -> None:
      venue = self.find_venue(venue_id)
      self.venue_liste.remove(venue)
