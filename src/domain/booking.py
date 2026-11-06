from domain.exceptions import PastDateError, CapacityError
from domain.user import User
from domain.venue import Venue
from domain.event import Event
from domain.repositories.venue_repository import VenueRepository
from datetime import datetime

class Booking:
    def __init__(self, id : int, assigned_event : int, booking_number : int, assigned_user : int, assigned_venue : int, booking_date : datetime, venue_repository : VenueRepository):
        if booking_date < datetime.now():
            raise PastDateError(booking_date)

        self.id = id
        self.assigned_event = assigned_event
        self.assigned_venue = assigned_venue
        self.booking_number = booking_number
        self.assigned_user = assigned_user
        self.booking_date = booking_date
        
        venue = venue_repository.find_venue(self.assigned_venue)
        venue.reserver_booking()
        venue_repository.save_venue(venue)
