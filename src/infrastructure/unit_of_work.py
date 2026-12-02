from sqlalchemy.exc import IntegrityError, InterfaceError, OperationalError
from sqlalchemy.orm import Session, sessionmaker

from application.unit_of_work import UnitOfWork
from infrastructure.exceptions import DatabaseUnavailableError, PersistenceConflictError
from infrastructure.repositories.in_memory import (
    InMemoryBookingRepository,
    InMemoryEventRepository,
    InMemoryRefreshTokenRepository,
    InMemoryUserRepository,
    InMemoryVenueRepository,
)
from infrastructure.repositories.postgres_booking_repository import PostgresBookingRepository
from infrastructure.repositories.postgres_event_repository import PostgresEventRepository
from infrastructure.repositories.postgres_user_repository import (
    PostgresRefreshTokenRepository,
    PostgresUserRepository,
)
from infrastructure.repositories.postgres_venue_repository import PostgresVenueRepository


class SqlAlchemyUnitOfWork(UnitOfWork):
    """Én database-session (= én transaktion) pr. `with uow:`-blok."""

    def __init__(self, session_factory: sessionmaker[Session]):
        self.session_factory = session_factory
        self.session: Session | None = None

    def __enter__(self) -> SqlAlchemyUnitOfWork:
        self.session = self.session_factory()
        self.venues = PostgresVenueRepository(self.session)
        self.events = PostgresEventRepository(self.session)
        self.bookings = PostgresBookingRepository(self.session)
        self.users = PostgresUserRepository(self.session)
        self.refresh_tokens = PostgresRefreshTokenRepository(self.session)
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        try:
            super().__exit__(exc_type, exc, tb)
        finally:
            self.session.close()
            self.session = None
        # Oversæt tekniske databasefejl til infrastruktur-exceptions, så de øvre lag
        # ikke behøver at kende SQLAlchemy.
        if isinstance(exc, IntegrityError):
            raise PersistenceConflictError() from exc
        if isinstance(exc, OperationalError | InterfaceError):
            raise DatabaseUnavailableError() from exc

    def commit(self) -> None:
        self.session.commit()

    def rollback(self) -> None:
        if self.session is not None:
            self.session.rollback()


class InMemoryUnitOfWork(UnitOfWork):
    """Test-double. Data lever i hukommelsen på tværs af `with`-blokke."""

    def __init__(self):
        self.venues = InMemoryVenueRepository()
        self.events = InMemoryEventRepository()
        self.bookings = InMemoryBookingRepository()
        self.users = InMemoryUserRepository()
        self.refresh_tokens = InMemoryRefreshTokenRepository()
        self.commit_count = 0

    def commit(self) -> None:
        self.commit_count += 1

    def rollback(self) -> None:
        pass
