from datetime import datetime

from sqlalchemy import exists, func, select
from sqlalchemy.orm import Session

from domain.entities.event import Event
from domain.exceptions import EventNotFoundError
from domain.repositories.event_repository import EventRepository
from domain.value_objects import TicketPrice, TimeSlot
from infrastructure.orm_models.event_orm import EventModel


def to_domain(model: EventModel) -> Event:
    return Event(
        id=model.id,
        title=model.title,
        description=model.description,
        venue_id=model.venue_id,
        time_slot=TimeSlot(model.start_time, model.end_time),
        ticket_price=TicketPrice(model.ticket_price),
        capacity=model.capacity,
        organizer_id=model.organizer_id,
        tickets_sold=model.tickets_sold,
    )


def _copy_to_model(event: Event, model: EventModel) -> None:
    model.title = event.title
    model.description = event.description
    model.venue_id = event.venue_id
    model.organizer_id = event.organizer_id
    model.start_time = event.start_time
    model.end_time = event.end_time
    model.ticket_price = event.ticket_price.amount
    model.capacity = event.capacity
    model.tickets_sold = event.tickets_sold


class PostgresEventRepository(EventRepository):
    def __init__(self, session: Session):
        self.session = session

    def _get_model(self, event_id: int, for_update: bool = False) -> EventModel:
        stmt = select(EventModel).where(EventModel.id == event_id)
        if for_update:
            # Pessimistisk lås: andre transaktioner der vil låse samme række venter,
            # indtil vores transaktion er committet. Forhindrer oversalg ved samtidighed.
            stmt = stmt.with_for_update(key_share=True)  # FOR NO KEY UPDATE
        model = self.session.scalars(stmt).first()
        if model is None:
            raise EventNotFoundError(event_id)
        return model

    def get(self, event_id: int) -> Event:
        return to_domain(self._get_model(event_id))

    def get_for_update(self, event_id: int) -> Event:
        return to_domain(self._get_model(event_id, for_update=True))

    def list(
        self,
        limit: int = 50,
        offset: int = 0,
        venue_id: int | None = None,
        starts_after: datetime | None = None,
    ) -> list[Event]:
        stmt = select(EventModel)
        if venue_id is not None:
            stmt = stmt.where(EventModel.venue_id == venue_id)
        if starts_after is not None:
            stmt = stmt.where(EventModel.start_time >= starts_after)
        stmt = stmt.order_by(EventModel.start_time, EventModel.id).limit(limit).offset(offset)
        return [to_domain(m) for m in self.session.scalars(stmt)]

    def find_in_window(
        self, venue_id: int, start: datetime, end: datetime, exclude_id: int | None = None
    ) -> list[Event]:
        # Interval-overlap: eksisterende.start < ny.slut AND eksisterende.slut > ny.start
        # Bruger indekset ix_events_venue_start (venue_id, start_time).
        stmt = select(EventModel).where(
            EventModel.venue_id == venue_id,
            EventModel.start_time < end,
            EventModel.end_time > start,
        )
        if exclude_id is not None:
            stmt = stmt.where(EventModel.id != exclude_id)
        return [to_domain(m) for m in self.session.scalars(stmt)]

    def exists_for_venue(self, venue_id: int) -> bool:
        return bool(self.session.scalar(select(exists().where(EventModel.venue_id == venue_id))))

    def max_capacity_for_venue(self, venue_id: int) -> int:
        # Én aggregeret forespørgsel (MAX) i stedet for at hente alle events ind i Python.
        stmt = select(func.coalesce(func.max(EventModel.capacity), 0)).where(
            EventModel.venue_id == venue_id
        )
        return int(self.session.scalar(stmt))

    def add(self, event: Event) -> Event:
        model = EventModel()
        _copy_to_model(event, model)
        self.session.add(model)
        self.session.flush()
        return to_domain(model)

    def update(self, event: Event) -> Event:
        model = self._get_model(event.id)
        _copy_to_model(event, model)
        self.session.flush()
        return event

    def delete(self, event_id: int) -> None:
        self.session.delete(self._get_model(event_id))
        self.session.flush()
