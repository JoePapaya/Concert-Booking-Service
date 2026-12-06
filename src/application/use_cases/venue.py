from application.authorization import require_role
from application.unit_of_work import UnitOfWork
from domain.entities.user import User
from domain.entities.venue import Venue
from domain.enums import UserRole
from domain.exceptions import CapacityError, VenueHasEventsError


class CreateVenueUseCase:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def execute(self, actor: User, name: str, address: str, capacity: int) -> Venue:
        require_role(actor, UserRole.ORGANIZER, UserRole.ADMIN)
        with self.uow:
            # Validering af navn, adresse og kapacitet sker i entiteten
            venue = self.uow.venues.add(Venue(None, name, address, capacity))
            self.uow.commit()
            return venue


class GetVenueUseCase:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def execute(self, venue_id: int) -> Venue:
        with self.uow:
            return self.uow.venues.get(venue_id)


class ListVenuesUseCase:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def execute(self, limit: int = 50, offset: int = 0) -> list[Venue]:
        with self.uow:
            return self.uow.venues.list(limit=limit, offset=offset)


class UpdateVenueUseCase:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def execute(self, actor: User, venue_id: int, name: str, address: str, capacity: int) -> Venue:
        require_role(actor, UserRole.ADMIN)
        with self.uow:
            venue = self.uow.venues.get(venue_id)
            largest_event = max(
                (e.capacity for e in self.uow.events.list(limit=10_000, venue_id=venue_id)),
                default=0,
            )
            if capacity < largest_event:
                raise CapacityError(
                    capacity,
                    f"Kapaciteten ({capacity}) er mindre end et eksisterende events "
                    f"kapacitet ({largest_event})",
                )
            venue.update(name, address, capacity)
            self.uow.venues.update(venue)
            self.uow.commit()
            return venue


class DeleteVenueUseCase:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def execute(self, actor: User, venue_id: int) -> None:
        require_role(actor, UserRole.ADMIN)
        with self.uow:
            self.uow.venues.get(venue_id)  # 404 hvis den ikke findes
            if self.uow.events.exists_for_venue(venue_id):
                raise VenueHasEventsError(venue_id)
            self.uow.venues.delete(venue_id)
            self.uow.commit()
