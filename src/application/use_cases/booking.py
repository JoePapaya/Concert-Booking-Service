from application.authorization import can_access_booking, require_can_book_for
from application.unit_of_work import UnitOfWork
from domain.booking_factory import BookingFactory
from domain.clock import Clock, utc_now
from domain.entities.booking import Booking
from domain.entities.user import User
from domain.enums import UserRole
from domain.exceptions import (
    BookingNotFoundError,
    DuplicateBookingError,
)
from domain.value_objects import TicketQuantity


def _get_accessible_booking(uow: UnitOfWork, actor: User, booking_id: int) -> Booking:
    booking = uow.bookings.get(booking_id)
    if not can_access_booking(actor, booking.assigned_user):
        # Vi svarer "findes ikke" frem for "adgang nægtet", så man ikke kan
        # gætte sig til andres booking-id'er (IDOR / OWASP A01).
        raise BookingNotFoundError(booking_id)
    return booking


class CreateBookingUseCase:
    def __init__(self, uow: UnitOfWork, booking_factory: BookingFactory):
        self.uow = uow
        self.booking_factory = booking_factory

    def execute(
        self, actor: User, event_id: int, quantity: int = 1, user_id: int | None = None
    ) -> Booking:
        target_user_id = user_id if user_id is not None else actor.id
        require_can_book_for(actor, target_user_id)

        with self.uow:
            if target_user_id != actor.id:
                self.uow.users.get(target_user_id)  # 404 hvis brugeren ikke findes

            # Lås eventet først, så samtidige bookinger til samme event serialiseres.
            event = self.uow.events.get_for_update(event_id)

            if self.uow.bookings.find_active(target_user_id, event_id) is not None:
                raise DuplicateBookingError(target_user_id, event_id)

            booking = self.booking_factory.create_booking(
                event, target_user_id, TicketQuantity(quantity)
            )
            booking = self.uow.bookings.add(booking)
            self.uow.events.update(event)
            self.uow.commit()
            return booking


class GetBookingUseCase:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def execute(self, actor: User, booking_id: int) -> Booking:
        with self.uow:
            return _get_accessible_booking(self.uow, actor, booking_id)


class ListBookingsUseCase:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def execute(self, actor: User, limit: int = 50, offset: int = 0) -> list[Booking]:
        with self.uow:
            user_filter = None if actor.role == UserRole.ADMIN else actor.id
            return self.uow.bookings.list(limit=limit, offset=offset, user_id=user_filter)


class ChangeBookingQuantityUseCase:
    def __init__(self, uow: UnitOfWork, clock: Clock = utc_now):
        self.uow = uow
        self.clock = clock

    def execute(self, actor: User, booking_id: int, new_quantity: int) -> Booking:
        with self.uow:
            booking = _get_accessible_booking(self.uow, actor, booking_id)
            event = self.uow.events.get_for_update(booking.assigned_event)
            # Domænet afgør det hele: startet? annulleret? udsolgt? + justering af beholdning.
            booking.change_quantity(TicketQuantity(new_quantity), event, self.clock())

            self.uow.bookings.update(booking)
            self.uow.events.update(event)
            self.uow.commit()
            return booking


class CancelBookingUseCase:
    def __init__(self, uow: UnitOfWork, clock: Clock = utc_now):
        self.uow = uow
        self.clock = clock

    def execute(self, actor: User, booking_id: int) -> Booking:
        with self.uow:
            booking = _get_accessible_booking(self.uow, actor, booking_id)
            event = self.uow.events.get_for_update(booking.assigned_event)
            # Use casen afgør kun *hvem* der må annullere efter start (adgang);
            # domænet afgør resten og frigiver billetterne.
            booking.cancel(event, self.clock(), allow_after_start=actor.role == UserRole.ADMIN)

            self.uow.bookings.update(booking)
            self.uow.events.update(event)
            self.uow.commit()
            return booking
