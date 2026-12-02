"""Exceptions på applikationsniveau (autentifikation/autorisation).

Disse er adskilt fra domænets exceptions, fordi "hvem må hvad" er en
applikationsregel - ikke en del af selve booking-domænet.
"""


class ApplicationError(Exception):
    """Rod for applikationslagets fejl."""


class AuthenticationError(ApplicationError):
    """Forkert e-mail/adgangskode. Beskeden er bevidst generisk (afslører ikke hvilken)."""

    def __init__(self, message: str = "Ugyldig e-mail eller adgangskode"):
        super().__init__(message)


class InvalidTokenError(ApplicationError):
    def __init__(self, message: str = "Ugyldigt eller udløbet token"):
        super().__init__(message)


class AuthorizationError(ApplicationError):
    def __init__(self, message: str = "Du har ikke rettigheder til denne handling"):
        super().__init__(message)
