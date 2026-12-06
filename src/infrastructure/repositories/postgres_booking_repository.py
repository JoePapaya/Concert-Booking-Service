from sqlalchemy import exists, select
from sqlalchemy.orm import Session

from domain.entities.booking import Booking
from domain.enums import BookingStatus
from domain.exceptions import BookingNotFoundError
from domain.repositories.booking_repository import BookingRepository
from domain.value_objects import BookingNumber, TicketPrice, TicketQuantity
from infrastructure.orm_models.booking_orm import BookingModel


def to_domain(model: BookingModel) -> Booking:
    return Booking(
        id=model.id,
        booking_number=BookingNumber(model.booking_number),
        assigned_event=model.event_id,
        assigned_user=model.user_id,
        quantity=TicketQuantity(model.quantity),
        unit_price=TicketPrice(model.unit_price),
        booking_date=model.booking_date,
        status=model.status,
    )


class PostgresBookingRepository(BookingRepository):
    def __init__(self, session: Session):
        self.session = session

    def _get_model(self, booking_id: int) -> BookingModel:
        model = self.session.get(BookingModel, booking_id)
        if model is None:
            raise BookingNotFoundError(booking_id)
        return model

    def get(self, booking_id: int) -> Booking:
        return to_domain(self._get_model(booking_id))

    def list(self, limit: int = 50, offset: int = 0, user_id: int | None = None) -> list[Booking]:
        stmt = select(BookingModel)
        if user_id is not None:
            stmt = stmt.where(BookingModel.user_id == user_id)
        stmt = stmt.order_by(BookingModel.id).limit(limit).offset(offset)
        return [to_domain(m) for m in self.session.scalars(stmt)]

    def find_active(self, user_id: int, event_id: int) -> Booking | None:
        stmt = select(BookingModel).where(
            BookingModel.user_id == user_id,
            BookingModel.event_id == event_id,
            BookingModel.status == BookingStatus.CONFIRMED,
        )
        model = self.session.scalars(stmt).first()
        return to_domain(model) if model else None

    def has_active_for_event(self, event_id: int) -> bool:
        stmt = select(
            exists().where(
                BookingModel.event_id == event_id,
                BookingModel.status == BookingStatus.CONFIRMED,
            )
        )
        return bool(self.session.scalar(stmt))

    def add(self, booking: Booking) -> Booking:
        model = BookingModel(
            booking_number=booking.booking_number.value,
            event_id=booking.assigned_event,
            user_id=booking.assigned_user,
            quantity=booking.quantity.value,
            unit_price=booking.unit_price.amount,
            booking_date=booking.booking_date,
            status=booking.status,
        )
        self.session.add(model)
        self.session.flush()
        return to_domain(model)

    def update(self, booking: Booking) -> Booking:
        model = self._get_model(booking.id)
        model.quantity = booking.quantity.value
        model.status = booking.status
        self.session.flush()
        return booking
