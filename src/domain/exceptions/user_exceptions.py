from .base import ConflictError, DomainValidationError, NotFoundError


class EmptyNameError(DomainValidationError):
    def __init__(self, invalid_name: str):
        self.invalid_name = invalid_name
        super().__init__(f"Navnet ({invalid_name}) må ikke være tomt")


class InvalidEmailError(DomainValidationError):
    def __init__(self, invalid_email: str):
        self.invalid_email = invalid_email
        super().__init__(f"Emailen {invalid_email} er desværre ugyldig, prøv igen")


class UserNotFoundError(NotFoundError):
    def __init__(self, user_id: int):
        self.user_id = user_id
        super().__init__(f"Bruger med id: {user_id} kunne ikke findes")


class EmailAlreadyExistsError(ConflictError):
    def __init__(self, email: str):
        self.email = email
        super().__init__("En bruger med denne e-mail findes allerede")


class WeakPasswordError(DomainValidationError):
    """Adgangskoden overholder ikke adgangskodepolitikken.

    Bemærk: selve adgangskoden gemmes bevidst IKKE på exception'en eller i beskeden,
    så den aldrig kan havne i logs eller fejlsvar.
    """

    def __init__(self, reason: str):
        self.reason = reason
        super().__init__(reason)
