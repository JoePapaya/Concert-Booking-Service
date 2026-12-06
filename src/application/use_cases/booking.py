from application.authorization import can_access_booking
from application.exceptions import AuthorizationError
from application.unit_of_work import UnitOfWork
from domain.booking_factory import BookingFactory
from domain.clock import Clock, utc_now
from domain.entities.booking import Booking
from domain.entities.user import User
from domain.enums import UserRole
from domain.exceptions import (
    BookingNotFoundError,
    DuplicateBookingError,
    EventAlreadyStartedError,
)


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
        # Kun admin må oprette bookinger på vegne af andre brugere.
        if user_id is not None and user_id != actor.id:
            if actor.role != UserRole.ADMIN:
                raise AuthorizationError("Du kan kun oprette bookinger til dig selv")
            target_user_id = user_id
        else:
            target_user_id = actor.id

        with self.uow:
            if target_user_id != actor.id:
                self.uow.users.get(target_user_id)  # 404 hvis brugeren ikke findes

            # Lås eventet først, så samtidige bookinger til samme event serialiseres.
            event = self.uow.events.get_for_update(event_id)

            if self.uow.bookings.find_active(target_user_id, event_id) is not None:
                raise DuplicateBookingError(target_user_id, event_id)

            booking = self.booking_factory.create_booking(event, target_user_id, quantity)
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
            if event.has_started(self.clock()):
                raise EventAlreadyStartedError(event.id)

            Booking.validate_quantity(new_quantity)
            delta = new_quantity - booking.quantity
            if delta > 0:
                event.reserve_tickets(delta)  # kaster SoldOutError før noget ændres
            booking.change_quantity(new_quantity)
            if delta < 0:
                event.release_tickets(-delta)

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
            if event.has_started(self.clock()) and actor.role != UserRole.ADMIN:
                raise EventAlreadyStartedError(event.id)

            booking.cancel()
            event.release_tickets(booking.quantity)

            self.uow.bookings.update(booking)
            self.uow.events.update(event)
            self.uow.commit()
            return booking
