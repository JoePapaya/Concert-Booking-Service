import pytest

from domain.entities.venue import Venue
from domain.exceptions import (
    CapacityError,
    DomainValidationError,
    EmptyAddressError,
    EmptyNameError,
)


def test_empty_name_error_raise_invalid_name_error_check():
    """Sikrer at systemet kaster EmptyNameError, hvis navnet på venue er tomt."""
    ugyldig_navn = ""
    with pytest.raises(EmptyNameError) as exc_info:
        Venue(id=12, name=ugyldig_navn, address="H.C. Andersens Boulevard 101", capacity=50)

    assert str(exc_info.value) == "Navnet () må ikke være tomt"
    assert exc_info.value.invalid_name == ugyldig_navn


def test_create_venue_with_empty_address_raises_empty_address_error():
    with pytest.raises(EmptyAddressError) as exc_info:
        Venue(id=12, name="Palads", address="", capacity=100)

    assert str(exc_info.value) == "Adressen () må ikke være tomt"
    assert exc_info.value.invalid_address == ""


def test_create_venue_with_invalid_capacity_error():
    ugyldig_kapacitet = 0
    with pytest.raises(CapacityError) as exc_info:
        Venue(id=12, name="Tivoli", address="København", capacity=ugyldig_kapacitet)

    assert str(exc_info.value) == f"Kapaciteten for venue kan ikke være ({ugyldig_kapacitet})"
    assert exc_info.value.no_capacity == ugyldig_kapacitet


def test_whitespace_only_name_is_rejected():
    with pytest.raises(EmptyNameError):
        Venue(id=1, name="   ", address="Vej 1", capacity=10)


def test_validation_errors_share_common_base_class():
    """Exception-hierarkiet: alle valideringsfejl kan fanges som DomainValidationError."""
    with pytest.raises(DomainValidationError):
        Venue(id=1, name="", address="Vej 1", capacity=10)


def test_update_validates_and_keeps_old_values_on_error():
    venue = Venue(id=1, name="Vega", address="Enghavevej 40", capacity=1500)
    with pytest.raises(CapacityError):
        venue.update("Vega", "Enghavevej 40", 0)
    assert venue.capacity == 1500

    venue.update("Store Vega", "Enghavevej 40", 1550)
    assert venue.name == "Store Vega"
    assert venue.capacity == 1550


def test_entities_are_compared_by_identity_not_attributes():
    assert Venue(1, "A", "Vej", 10) == Venue(1, "B", "Anden vej", 20)
    assert Venue(1, "A", "Vej", 10) != Venue(2, "A", "Vej", 10)


def test_venue_can_host_event_up_to_its_capacity():
    venue = Venue(id=1, name="Vega", address="Enghavevej 40", capacity=100)
    venue.ensure_can_host(100)
    with pytest.raises(CapacityError):
        venue.ensure_can_host(101)


def test_venue_cannot_shrink_below_its_largest_event():
    venue = Venue(id=1, name="Vega", address="Enghavevej 40", capacity=100)
    with pytest.raises(CapacityError):
        venue.update("Vega", "Enghavevej 40", 50, largest_event_capacity=80)
    assert venue.capacity == 100  # uændret
    venue.update("Vega", "Enghavevej 40", 80, largest_event_capacity=80)
    assert venue.capacity == 80
