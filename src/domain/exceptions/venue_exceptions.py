from .base import DomainError

class EmptyAddressError(DomainError):
    def __init__(self, invalid_address : str):
        self.invalid_address = invalid_address
        super().__init__(f"Adressen ({invalid_address}) må ikke være tomt")

class CapacityError(DomainError):
    def __init__(self, no_capacity : int):
        self.no_capacity = no_capacity
        super().__init__(f"Kapaciteten for venue kan ikke være ({no_capacity})")