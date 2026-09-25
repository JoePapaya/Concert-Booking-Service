import pytest

from domain.exceptions import EmptyNameError, EmptyAddressError, CapacityError
from domain.venue import Venue


def test_empty_name_error_raise_invalid_name_attribute():
    """Sikrer at systemet kaster EmptyNameError, hvis navnet på venue er tomt."""
    with pytest.raises(EmptyNameError) as exc_info:
        Venue(id=12, name="", address="H.C. Andersens boulevard 101, København", capacity=50)

    assert str(exc_info.value) == "Navnet () må ikke være tomt"


def test_create_venue_with_empty_address_raises_empty_address_error():
    """Sikrer at EmptyAddressError kastes hvis adresse er tom."""    
    with pytest.raises(EmptyAddressError) as exc_info:
        Venue(id=12, name="Palads", address="", capacity=100)
        
    assert str(exc_info.value) == "Adressen () må ikke være tomt"


def test_create_venue_with_invalid_capacity_error():
    """Sikrer at systemet kaster CapacityError, hvis capacity er mindre end 1"""
    ugyldig_kapacitet = 0
    with pytest.raises(CapacityError) as exc_info:
        Venue(id=12, name="Tivoli", address="København", capacity=0)

    assert str(exc_info.value) == "Kapaciteten for venue kan ikke være (0)"
    assert exc_info.value.no_capacity == ugyldig_kapacitet