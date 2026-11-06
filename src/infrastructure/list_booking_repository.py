from domain.booking import Booking
from domain.exceptions.booking_exceptions import BookingNotFoundError
from domain.repositories.booking_repository import BookingRepository

class ListBookingRepository(BookingRepository):

    def __init__(self):
        self.bookings = []

    def find_booking(self, booking_id: int) -> Booking:
        for booking in self.bookings:
            if booking.id == booking_id:
                return booking
   
        raise BookingNotFoundError(booking_id)

    def save_booking(self, booking: Booking) -> Booking:
        self.bookings.append(booking)
        return booking


    def delete_booking(self, booking_id : int) -> None:
        booking = self.find_booking(booking_id)
        self.bookings.remove(booking)