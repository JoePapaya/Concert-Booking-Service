from abc import ABC, abstractmethod
from ..booking import Booking

class BookingRepository(ABC):
    @abstractmethod
    def find_booking (self, booking_id: int) -> Booking:
        pass
    @abstractmethod
    def save_booking (self, booking: Booking) -> Booking:
        pass
    @abstractmethod
    def delete_booking(self, booking_id: int) -> None:
        pass