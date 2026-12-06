import pytest

from application.exceptions import AuthorizationError
from application.use_cases.venue import (
    CreateVenueUseCase,
    DeleteVenueUseCase,
    ListVenuesUseCase,
    UpdateVenueUseCase,
)
from domain.enums import UserRole
from domain.exceptions import CapacityError, VenueHasEventsError, VenueNotFoundError
from tests.helpers import make_event


def test_organizer_can_create_venue(uow, make_user):
    venue = CreateVenueUseCase(uow).execute(make_user(UserRole.ORGANIZER), "Vega", "Vej 1", 1500)
    assert venue.id == 1
    assert [v.name for v in ListVenuesUseCase(uow).execute()] == ["Vega"]


def test_customer_cannot_create_venue(uow, make_user):
    with pytest.raises(AuthorizationError):
        CreateVenueUseCase(uow).execute(make_user(), "Vega", "Vej 1", 1500)


def test_only_admin_can_update_venue(uow, make_user):
    venue = CreateVenueUseCase(uow).execute(make_user(UserRole.ADMIN), "Vega", "Vej 1", 100)
    with pytest.raises(AuthorizationError):
        UpdateVenueUseCase(uow).execute(make_user(UserRole.ORGANIZER), venue.id, "X", "Y", 10)


def test_venue_capacity_cannot_shrink_below_event_capacity(uow, make_user):
    admin = make_user(UserRole.ADMIN)
    venue = CreateVenueUseCase(uow).execute(admin, "Vega", "Vej 1", 100)
    uow.events.add(make_event(venue_id=venue.id, capacity=80))
    with pytest.raises(CapacityError):
        UpdateVenueUseCase(uow).execute(admin, venue.id, "Vega", "Vej 1", 50)


def test_cannot_delete_venue_with_events(uow, make_user):
    admin = make_user(UserRole.ADMIN)
    venue = CreateVenueUseCase(uow).execute(admin, "Vega", "Vej 1", 100)
    uow.events.add(make_event(venue_id=venue.id))
    with pytest.raises(VenueHasEventsError):
        DeleteVenueUseCase(uow).execute(admin, venue.id)


def test_delete_venue(uow, make_user):
    admin = make_user(UserRole.ADMIN)
    venue = CreateVenueUseCase(uow).execute(admin, "Vega", "Vej 1", 100)
    DeleteVenueUseCase(uow).execute(admin, venue.id)
    with pytest.raises(VenueNotFoundError):
        uow.venues.get(venue.id)
