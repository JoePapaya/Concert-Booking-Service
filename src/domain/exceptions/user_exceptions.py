from .base import DomainError

class EmptyNameError(DomainError):
    def __init__(self, invalid_name : str):
        self.invalid_name = invalid_name
        super().__init__(f"Navnet ({invalid_name}) må ikke være tomt")


class InvalidEmailError(DomainError):
    def __init__(self, invalid_email : str):
        self.invalid_email = invalid_email
        super().__init__(f"Emailen {invalid_email} er desværre ugyldig, prøv igen")

