"""Unit of Work pattern (Percival & Gregory kap. 6).

En Unit of Work samler alle repositories om én fælles transaktion. En use case
arbejder inden for `with uow:` og kalder `uow.commit()` når alt er lykkedes.
Hvis der kastes en exception inden commit, rulles hele transaktionen tilbage -
fx må en booking aldrig gemmes uden at billetbeholdningen også opdateres.
"""

from abc import ABC, abstractmethod

from application.ports import RefreshTokenRepository
from domain.repositories.booking_repository import BookingRepository
from domain.repositories.event_repository import EventRepository
from domain.repositories.user_repository import UserRepository
from domain.repositories.venue_repository import VenueRepository


class UnitOfWork(ABC):
    venues: VenueRepository
    events: EventRepository
    bookings: BookingRepository
    users: UserRepository
    refresh_tokens: RefreshTokenRepository

    def __enter__(self) -> UnitOfWork:
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        # Rul altid tilbage ved exit; er der allerede committet, er rollback en no-op.
        self.rollback()

    @abstractmethod
    def commit(self) -> None: ...

    @abstractmethod
    def rollback(self) -> None: ...
