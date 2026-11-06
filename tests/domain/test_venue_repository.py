from domain.venue import Venue
from infrastructure.list_venue_repository import ListVenueRepository
from domain.exceptions import VenueNotFoundError



def test_saving_and_getting_venue():
    """SKal teste at metoderne til at gemme og finde et bestemt venue virker"""

    test_venue = Venue(12, "palads", "KBH", 300)

    repository = ListVenueRepository()

    repository.save_venue(test_venue)

    found_venue = repository.find_venue(12)

    assert found_venue == test_venue
        
    
    
   
