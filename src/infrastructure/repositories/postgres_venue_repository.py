from sqlalchemy import select
from sqlalchemy.orm import Session

from domain.entities.venue import Venue
from domain.exceptions import VenueNotFoundError
from domain.repositories.venue_repository import VenueRepository
from infrastructure.orm_models.venue_orm import VenueModel


def to_domain(model: VenueModel) -> Venue:
    return Venue(id=model.id, name=model.name, address=model.address, capacity=model.capacity)


class PostgresVenueRepository(VenueRepository):
    def __init__(self, session: Session):
        self.session = session

    def _get_model(self, venue_id: int) -> VenueModel:
        model = self.session.get(VenueModel, venue_id)
        if model is None:
            raise VenueNotFoundError(venue_id)
        return model

    def get(self, venue_id: int) -> Venue:
        return to_domain(self._get_model(venue_id))

    def get_for_update(self, venue_id: int) -> Venue:
        stmt = select(VenueModel).where(VenueModel.id == venue_id).with_for_update(key_share=True)
        model = self.session.scalars(stmt).first()
        if model is None:
            raise VenueNotFoundError(venue_id)
        return to_domain(model)

    def list(self, limit: int = 50, offset: int = 0) -> list[Venue]:
        stmt = select(VenueModel).order_by(VenueModel.id).limit(limit).offset(offset)
        return [to_domain(m) for m in self.session.scalars(stmt)]

    def add(self, venue: Venue) -> Venue:
        model = VenueModel(name=venue.name, address=venue.address, capacity=venue.capacity)
        self.session.add(model)
        self.session.flush()  # henter auto-genereret id fra databasen
        return to_domain(model)

    def update(self, venue: Venue) -> Venue:
        model = self._get_model(venue.id)
        model.name = venue.name
        model.address = venue.address
        model.capacity = venue.capacity
        self.session.flush()
        return venue

    def delete(self, venue_id: int) -> None:
        self.session.delete(self._get_model(venue_id))
        self.session.flush()
