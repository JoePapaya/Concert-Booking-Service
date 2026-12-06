from datetime import UTC, datetime

from .base import ConflictError, DomainValidationError, NotFoundError


class PastDateError(DomainValidationError):
    def __init__(self, past_date: datetime):
        self.past_date = past_date
        now = datetime.now(UTC) if past_date.tzinfo else datetime.now()
        date_now = now.strftime("%Y-%m-%d %H:%M")
        formatted_past_date = past_date.strftime("%Y-%m-%d %H:%M")
        super().__init__(
            f"Datoen skal være efter (Nu: {date_now}), "
            f"den indtastede dato er ({formatted_past_date})"
        )


class BookingNotFoundError(NotFoundError):
    def __init__(self, invalid_id: int):
        self.invalid_id = invalid_id
        super().__init__(f"Det valgte id: {invalid_id} kunne ikke findes i listen over bookinger")


class InvalidQuantityError(DomainValidationError):
    def __init__(self, quantity: int, max_quantity: int):
        self.quantity = quantity
        self.max_quantity = max_quantity
        super().__init__(f"Antal billetter skal være mellem 1 og {max_quantity} (fik {quantity})")


class DuplicateBookingError(ConflictError):
    def __init__(self, user_id: int, event_id: int):
        self.user_id = user_id
        self.event_id = event_id
        super().__init__(
            f"Brugeren har allerede en aktiv booking til event {event_id}. "
            "Ret antallet af billetter på den eksisterende booking i stedet."
        )


class BookingAlreadyCancelledError(ConflictError):
    def __init__(self, booking_id: int):
        self.booking_id = booking_id
        super().__init__(f"Booking {booking_id} er allerede annulleret")


class InvalidBookingNumberError(DomainValidationError):
    def __init__(self, invalid_number: str):
        self.invalid_number = invalid_number
        super().__init__(f"Bookingnummeret ({invalid_number}) har et ugyldigt format")
