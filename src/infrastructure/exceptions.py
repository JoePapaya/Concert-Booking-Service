"""Infrastruktur-exceptions - adskilt fra domænets exceptions.

Domænet ved intet om databaser; tekniske fejl (forbindelse tabt, constraint-brud)
oversættes her til fejl, som API-laget kan håndtere generisk (503/409).
"""


class InfrastructureError(Exception):
    """Rod for tekniske fejl i infrastrukturen."""


class DatabaseUnavailableError(InfrastructureError):
    def __init__(self, message: str = "Databasen er midlertidigt utilgængelig"):
        super().__init__(message)


class PersistenceConflictError(InfrastructureError):
    """En database-constraint blev brudt (fx unik e-mail ved samtidige oprettelser)."""

    def __init__(self, message: str = "Data er i konflikt med eksisterende data"):
        super().__init__(message)
