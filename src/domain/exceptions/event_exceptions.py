from .base import ConflictError, DomainValidationError, NotFoundError


class EventNotFoundError(NotFoundError):
    def __init__(self, invalid_id: int):
        self.invalid_id = invalid_id
        super().__init__(f"Eventet med id: ({invalid_id}) kunne ikke findes")


class InvalidTimeRangeError(DomainValidationError):
    def __init__(self, start, end):
        self.start = start
        self.end = end
        super().__init__("Sluttidspunktet for eventet skal ligge efter starttidspunktet")


class InvalidPriceError(DomainValidationError):
    def __init__(self, amount):
        self.amount = amount
        super().__init__(f"Prisen kan ikke være negativ ({amount})")


class SoldOutError(ConflictError):
    def __init__(self, event_id: int, requested: int, available: int):
        self.event_id = event_id
        self.requested = requested
        self.available = available
        super().__init__(
            f"Der er ikke nok billetter til event {event_id}: "
            f"ønsket {requested}, tilgængelige {available}"
        )


class EventAlreadyStartedError(ConflictError):
    def __init__(self, event_id: int):
        self.event_id = event_id
        super().__init__(f"Event {event_id} er allerede startet og kan ikke bookes/ændres")


class EventHasBookingsError(ConflictError):
    def __init__(self, event_id: int):
        self.event_id = event_id
        super().__init__(f"Event {event_id} har aktive bookinger og kan ikke slettes")


class EventTitleTooLongError(DomainValidationError):
    def __init__(self, event_title: str, max_length: int):
        self.event_title = event_title
        self.max_length = max_length
        super().__init__(f"Eventet kan max have en titel med længden {max_length} karakterer")
