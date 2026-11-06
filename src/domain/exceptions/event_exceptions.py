from .base import DomainError

class EventNotFound(DomainError):
    def __init__(self, invalid_id : str):
        self.invalid_id = invalid_id
        super().__init__(f"Eventet med id: ({invalid_id}) kunne ikke findes")