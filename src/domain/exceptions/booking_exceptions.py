from .base import DomainError
from datetime import datetime

class PastDateError(DomainError):
    def __init__(self, past_date):
        self.past_date = past_date
        date_now = datetime.now().strftime("%Y-%m-%d %H:%M")
        formatted_past_date = past_date.strftime("%Y-%m-%d %H:%M")
        super().__init__(f"Datoen for bookingen skal være efter (Nu: {date_now}), den indtastede dato er ({formatted_past_date})")


class BookingNotFoundError(DomainError):
    def __init__(self, invalid_id : int):
        self.invalid_id = invalid_id
        super().__init__(f"Det valgte id: {invalid_id} kunne ikke findes i listen over bookinger")