"""Rod-exceptions for domænelaget.

Hierarkiet er lagt op efter *betydning* og ikke efter entitet, så API-laget kan
oversætte fejl til HTTP-statuskoder uden at kende hver enkelt konkrete fejl:

    DomainError
    ├── DomainValidationError   -> 400  (ugyldige data / brudte invarianter)
    ├── NotFoundError           -> 404  (entitet findes ikke)
    └── ConflictError           -> 409  (forretningsregel i konflikt med nuværende tilstand)
"""


class DomainError(ValueError):
    """Kerne-exception for alle fejl på domæne-niveau."""


class DomainValidationError(DomainError):
    """Data overholder ikke domænets regler (fx tomt navn, negativ pris, for langt navn)."""


class NotFoundError(DomainError):
    """En efterspurgt entitet findes ikke."""


class ConflictError(DomainError):
    """Handlingen er i konflikt med systemets nuværende tilstand (fx udsolgt)."""
