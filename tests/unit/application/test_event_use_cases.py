from datetime import timedelta

import pytest

from application.booking_use_cases import CreateBookingUseCase
from application.event_use_cases import (
    CreateEventUseCase,
    DeleteEventUseCase,
    EventData,
    ListEventsUseCase,
    UpdateEventUseCase,
)
from application.exceptions import AuthorizationError
from domain.booking_factory import BookingFactory
from domain.enums import UserRole
from domain.exceptions import (
    CapacityError,
    EventHasBookingsError,
    PastDateError,
    VenueNotFoundError,
    VenueUnavailableError,
)
from domain.strategies.pris_beregner_strategi import StandardPrisStrategi
from tests.helpers import future, make_venue


@pytest.fixture
def venue(uow):
    return uow.venues.add(make_venue(capacity=1000))


def data(venue_id, start=None, hours=3, capacity=None, title="Koncert"):
    start = start or future(days=30)
    return EventData(title, "", venue_id, start, start + timedelta(hours=hours), 250, capacity)


def test_organizer_creates_event_with_venue_capacity_as_default(uow, venue, make_user):
    organizer = make_user(UserRole.ORGANIZER)
    event = CreateEventUseCase(uow).execute(organizer, data(venue.id))
    assert event.capacity == 1000
    assert event.organizer_id == organizer.id


def test_customer_cannot_create_event(uow, venue, make_user):
    with pytest.raises(AuthorizationError):
        CreateEventUseCase(uow).execute(make_user(), data(venue.id))


def test_event_on_unknown_venue(uow, make_user):
    with pytest.raises(VenueNotFoundError):
        CreateEventUseCase(uow).execute(make_user(UserRole.ADMIN), data(999))


def test_event_cannot_start_in_the_past(uow, venue, make_user):
    with pytest.raises(PastDateError):
        CreateEventUseCase(uow).execute(make_user(UserRole.ADMIN), data(venue.id, start=future(-1)))


def test_event_capacity_cannot_exceed_venue(uow, venue, make_user):
    with pytest.raises(CapacityError):
        CreateEventUseCase(uow).execute(make_user(UserRole.ADMIN), data(venue.id, capacity=1001))


def test_venue_cannot_be_double_booked(uow, venue, make_user):
    admin = make_user(UserRole.ADMIN)
    start = future(days=10)
    first = CreateEventUseCase(uow).execute(admin, data(venue.id, start=start, hours=3))

    with pytest.raises(VenueUnavailableError) as exc_info:
        CreateEventUseCase(uow).execute(
            admin, data(venue.id, start=start + timedelta(hours=2), hours=2)
        )
    assert exc_info.value.conflicting_event_ids == [first.id]

    # Back-to-back er tilladt: starter præcis når det forrige slutter.
    CreateEventUseCase(uow).execute(admin, data(venue.id, start=start + timedelta(hours=3)))


def test_same_time_on_different_venues_is_allowed(uow, venue, make_user):
    admin = make_user(UserRole.ADMIN)
    other_venue = uow.venues.add(make_venue(name="Pumpehuset"))
    start = future(days=10)
    CreateEventUseCase(uow).execute(admin, data(venue.id, start=start))
    CreateEventUseCase(uow).execute(admin, data(other_venue.id, start=start))


def test_organizer_can_only_update_own_events(uow, venue, make_user):
    owner, other = make_user(UserRole.ORGANIZER), make_user(UserRole.ORGANIZER)
    event = CreateEventUseCase(uow).execute(owner, data(venue.id))

    with pytest.raises(AuthorizationError):
        UpdateEventUseCase(uow).execute(other, event.id, data(venue.id, title="Hacket"))

    updated = UpdateEventUseCase(uow).execute(
        owner, event.id, data(venue.id, start=event.start_time, title="Ny titel")
    )
    assert updated.title == "Ny titel"


def test_update_does_not_conflict_with_itself(uow, venue, make_user):
    admin = make_user(UserRole.ADMIN)
    event = CreateEventUseCase(uow).execute(admin, data(venue.id, hours=2))
    UpdateEventUseCase(uow).execute(
        admin, event.id, data(venue.id, start=event.start_time, hours=3)
    )


def test_cannot_delete_event_with_active_bookings(uow, venue, make_user):
    admin = make_user(UserRole.ADMIN)
    event = CreateEventUseCase(uow).execute(admin, data(venue.id))
    CreateBookingUseCase(uow, BookingFactory(StandardPrisStrategi())).execute(make_user(), event.id)
    with pytest.raises(EventHasBookingsError):
        DeleteEventUseCase(uow).execute(admin, event.id)


def test_list_events_filters_by_venue(uow, venue, make_user):
    admin = make_user(UserRole.ADMIN)
    other_venue = uow.venues.add(make_venue(name="Loppen"))
    CreateEventUseCase(uow).execute(admin, data(venue.id))
    CreateEventUseCase(uow).execute(admin, data(other_venue.id))
    assert [e.venue_id for e in ListEventsUseCase(uow).execute(venue_id=venue.id)] == [venue.id]
