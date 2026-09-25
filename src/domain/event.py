from domain.venue import Venue 
from datetime import datetime

from domain.value_objects import TicketPrice

class Event():
    def __init__(self, id : int, title: str, description : str, venue_id : Venue.id, start_time : datetime, ticket_price : TicketPrice, capacity : int):
        self.id = id
        self.title = title
        self.description = description
        self.venue_id = venue_id
        self.start_time = start_time
        self.ticket_price = ticket_price
        self.available_tickets = capacity



    