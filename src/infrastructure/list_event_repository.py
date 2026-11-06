# src/infrastructure/list_event_repository.py
from domain.event import Event
from domain.exceptions import EventNotFoundError
from domain.repositories.event_repository import EventRepository


class ListEventRepository(EventRepository):

    def __init__(self):
        self.events = []

    def find_event(self, event_id: int) -> Event:
        for event in self.events:
            if event.id == event_id:
                return event
        raise EventNotFoundError(event_id)

    def save_event(self, event: Event) -> Event:
        self.events.append(event)
        return event

    def delete_event(self, event_id : int) -> None:
        booking = self.find_event(event_id)
        self.events.remove(booking)
    

  