from abc import ABC, abstractmethod

from domain.entities.booking import Booking


class BookingRepository(ABC):
    @abstractmethod
    def get(self, booking_id: int) -> Booking:
        """Returnerer booking eller kaster BookingNotFoundError."""

    @abstractmethod
    def list(
        self, limit: int = 50, offset: int = 0, user_id: int | None = None
    ) -> list[Booking]: ...

    @abstractmethod
    def find_active(self, user_id: int, event_id: int) -> Booking | None:
        """Brugerens aktive booking til eventet (bruges til dobbeltbookings-tjek)."""

    @abstractmethod
    def has_active_for_event(self, event_id: int) -> bool: ...

    @abstractmethod
    def add(self, booking: Booking) -> Booking: ...

    @abstractmethod
    def update(self, booking: Booking) -> Booking: ...
