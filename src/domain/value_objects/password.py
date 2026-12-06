"""Adgangskoder: klartekst (`Password`) og hash (`PasswordHash`) er to sider af samme
begreb og ligger derfor sammen. Som separate typer kan de ikke forveksles."""

from dataclasses import dataclass

from domain.exceptions import DomainValidationError, WeakPasswordError


@dataclass(frozen=True, repr=False)
class Password:
    """En adgangskode i klartekst, der overholder adgangskodepolitikken.

    Lever kun kortvarigt: use casen validerer den, hasher den og smider den væk. Den
    gemmes aldrig på en entitet. `repr` skjuler værdien, så den ikke havner i logs.

    Grænsen på 72 bytes ligger bevidst IKKE her: den skyldes bcrypt (en teknisk detalje
    i infrastrukturen) og håndhæves derfor i API-laget.
    """

    MIN_LENGTH = 8

    value: str

    def __post_init__(self):
        if not self.value or len(self.value) < self.MIN_LENGTH:
            raise WeakPasswordError(f"Adgangskoden skal være mindst {self.MIN_LENGTH} tegn lang")
        if self.value.isdigit() or self.value.isalpha():
            raise WeakPasswordError("Adgangskoden skal indeholde både bogstaver og tal/tegn")

    def __repr__(self) -> str:
        return "Password('***')"

    __str__ = __repr__


@dataclass(frozen=True, repr=False)
class PasswordHash:
    """En hashet adgangskode (fx bcrypt). Det er den eneste form, en User kender.

    Som selvstændig type kan en klartekst-adgangskode ikke ved en fejl gemmes som hash,
    og `repr` skjuler værdien overalt, hvor objektet bliver logget.
    """

    value: str

    def __post_init__(self):
        if not self.value:
            raise DomainValidationError("Password-hash må ikke være tom")

    def __repr__(self) -> str:
        return "PasswordHash('***')"

    __str__ = __repr__
