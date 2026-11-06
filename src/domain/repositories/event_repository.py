from abc import ABC, abstractmethod
from ..event import Event

class EventRepository(ABC):
    @abstractmethod
    def find_event (self, event_id: int) -> Event:
        pass
    @abstractmethod
    def save_event (self, event: Event) -> Event:
        pass
    @abstractmethod
    def delete_event(self, event_id: int) -> None:
        pass

