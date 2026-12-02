from .base import ConflictError, DomainValidationError, NotFoundError


class EmptyAddressError(DomainValidationError):
    def __init__(self, invalid_address: str):
        self.invalid_address = invalid_address
        super().__init__(f"Adressen ({invalid_address}) må ikke være tomt")


class CapacityError(DomainValidationError):
    def __init__(self, no_capacity: int, message: str | None = None):
        self.no_capacity = no_capacity
        super().__init__(message or f"Kapaciteten for venue kan ikke være ({no_capacity})")


class VenueNotFoundError(NotFoundError):
    def __init__(self, invalid_id: int):
        self.invalid_id = invalid_id
        super().__init__(f"Det valgte id: {invalid_id} kunne ikke findes i listen over venues")


class VenueHasEventsError(ConflictError):
    def __init__(self, venue_id: int):
        self.venue_id = venue_id
        super().__init__(f"Venue {venue_id} kan ikke slettes, da der er events tilknyttet")


class VenueUnavailableError(ConflictError):
    """Kastes når et event overlapper tidsmæssigt med et andet event på samme venue."""

    def __init__(self, venue_id: int, conflicting_event_ids: list[int]):
        self.venue_id = venue_id
        self.conflicting_event_ids = conflicting_event_ids
        ids = ", ".join(str(i) for i in conflicting_event_ids)
        super().__init__(
            f"Venue {venue_id} er allerede booket i det valgte tidsrum (overlapper event: {ids})"
        )
