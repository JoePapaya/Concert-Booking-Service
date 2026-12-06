import pytest

from application.exceptions import AuthorizationError
from application.use_cases.booking import (
    CancelBookingUseCase,
    ChangeBookingQuantityUseCase,
    CreateBookingUseCase,
    GetBookingUseCase,
    ListBookingsUseCase,
)
from domain.booking_factory import BookingFactory
from domain.enums import BookingStatus, UserRole
from domain.exceptions import (
    BookingNotFoundError,
    DuplicateBookingError,
    EventAlreadyStartedError,
    EventNotFoundError,
    InvalidQuantityError,
    SoldOutError,
)
from domain.strategies.pris_beregner_strategi import StandardPrisStrategi
from tests.helpers import future, make_event, make_venue


@pytest.fixture
def event(uow):
    venue = uow.venues.add(make_venue(capacity=100))
    return uow.events.add(make_event(venue_id=venue.id, capacity=5, price=300))


@pytest.fixture
def create_booking(uow):
    return CreateBookingUseCase(uow, BookingFactory(StandardPrisStrategi()))


def test_create_booking_reserves_tickets_and_commits(uow, event, make_user, create_booking):
    customer = make_user()
    booking = create_booking.execute(customer, event.id, quantity=2)

    assert booking.id is not None
    assert booking.assigned_user == customer.id
    assert float(booking.total_price) == 600.0
    assert uow.events.get(event.id).available_tickets == 3
    assert uow.commit_count == 1


@pytest.mark.parametrize("quantity", [0, 11])
def test_invalid_quantity_does_not_reserve_tickets(uow, event, make_user, create_booking, quantity):
    with pytest.raises(InvalidQuantityError):
        create_booking.execute(make_user(), event.id, quantity=quantity)
    assert uow.events.get(event.id).tickets_sold == 0


def test_booking_unknown_event_raises_not_found(make_user, create_booking):
    with pytest.raises(EventNotFoundError):
        create_booking.execute(make_user(), event_id=999)


def test_no_double_booking_for_same_user_and_event(event, make_user, create_booking):
    customer = make_user()
    create_booking.execute(customer, event.id)
    with pytest.raises(DuplicateBookingError):
        create_booking.execute(customer, event.id)


def test_user_can_book_again_after_cancelling(uow, event, make_user, create_booking):
    customer = make_user()
    first = create_booking.execute(customer, event.id)
    CancelBookingUseCase(uow).execute(customer, first.id)
    second = create_booking.execute(customer, event.id)
    assert second.id != first.id


def test_capacity_check_prevents_overselling(event, make_user, create_booking):
    create_booking.execute(make_user(), event.id, quantity=4)
    with pytest.raises(SoldOutError):
        create_booking.execute(make_user(), event.id, quantity=2)


def test_customer_cannot_book_on_behalf_of_others(event, make_user, create_booking):
    customer, other = make_user(), make_user()
    with pytest.raises(AuthorizationError):
        create_booking.execute(customer, event.id, user_id=other.id)


def test_admin_can_book_on_behalf_of_others(event, make_user, create_booking):
    admin, customer = make_user(UserRole.ADMIN), make_user()
    booking = create_booking.execute(admin, event.id, user_id=customer.id)
    assert booking.assigned_user == customer.id


def test_users_only_see_own_bookings_admin_sees_all(uow, event, make_user, create_booking):
    alice, bob, admin = make_user(), make_user(), make_user(UserRole.ADMIN)
    booking = create_booking.execute(alice, event.id)
    create_booking.execute(bob, event.id)

    assert [b.assigned_user for b in ListBookingsUseCase(uow).execute(alice)] == [alice.id]
    assert len(ListBookingsUseCase(uow).execute(admin)) == 2
    with pytest.raises(BookingNotFoundError):
        GetBookingUseCase(uow).execute(bob, booking.id)


def test_cancel_releases_tickets(uow, event, make_user, create_booking):
    customer = make_user()
    booking = create_booking.execute(customer, event.id, quantity=3)
    cancelled = CancelBookingUseCase(uow).execute(customer, booking.id)

    assert cancelled.status == BookingStatus.CANCELLED
    assert uow.events.get(event.id).available_tickets == 5


def test_change_quantity_adjusts_event_inventory(uow, event, make_user, create_booking):
    customer = make_user()
    booking = create_booking.execute(customer, event.id, quantity=1)
    change = ChangeBookingQuantityUseCase(uow)

    change.execute(customer, booking.id, 4)
    assert uow.events.get(event.id).tickets_sold == 4
    change.execute(customer, booking.id, 2)
    assert uow.events.get(event.id).tickets_sold == 2


def test_change_quantity_beyond_capacity_changes_nothing(uow, event, make_user, create_booking):
    customer = make_user()
    booking = create_booking.execute(customer, event.id, quantity=2)
    with pytest.raises(SoldOutError):
        ChangeBookingQuantityUseCase(uow).execute(customer, booking.id, 9)
    assert uow.bookings.get(booking.id).quantity.value == 2
    assert uow.events.get(event.id).tickets_sold == 2


def test_customer_cannot_cancel_after_event_started(uow, event, make_user, create_booking):
    customer = make_user()
    booking = create_booking.execute(customer, event.id)
    late_clock = lambda: future(days=60)  # noqa: E731
    with pytest.raises(EventAlreadyStartedError):
        CancelBookingUseCase(uow, clock=late_clock).execute(customer, booking.id)
