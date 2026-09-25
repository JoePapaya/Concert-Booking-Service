from domain.exceptions import PastDateError, CapacityError
from domain.user import User
from domain.venue import Venue
from datetime import datetime

class Booking:
    def __init__(self, id : int, booking_number : int, assigned_user : int, assigned_venue : int, booking_date : datetime, ):
        if booking_date < datetime.now():
            raise PastDateError(booking_date)

        self.id = id
        self.assigned_venue = assigned_venue
        self.assigned_venue.reserver_booking()
        self.booking_number = booking_number
        self.assigned_user = assigned_user
        self.booking_date = booking_date
        
