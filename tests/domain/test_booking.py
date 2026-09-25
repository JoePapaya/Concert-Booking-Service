import pytest
from datetime import datetime, timedelta

from domain.exceptions import PastDateError, CapacityError

from domain.booking import Booking
from domain.user import User
from domain.venue import Venue
from domain.enums import UserRole

def test_past_date_error():
    """Sikrer at man ikke kan booke i datiden"""
    test_user = User(id = 12, name="Hans hansen", email="Hej@hotmail.dom", password="12345", role = UserRole)
    test_venue = Venue(id=12, name="Palads", address="KBH", capacity=100)
    datid = datetime.now() - timedelta(hours=5)
    with pytest.raises(PastDateError) as exc_info:

        Booking(
                id=20,
                booking_number=10, 
                assigned_user=test_user, 
                assigned_venue=test_venue, 
                booking_date=datid,
                )
    
    formatteret_datid = datid.strftime("%Y-%m-%d %H:%M")
    assert exc_info.value.past_date == datid
    assert formatteret_datid in str(exc_info.value)


def test_no_capacity_booking():
    """Sikrer at man ikke kan booke hvis der ikke er capacitet på venue"""
    test_user = User(id = 12, name="Hans hansen", email="Hej@hotmail.dom", password="12345", role = UserRole)
    test_udsolgt_venue = Venue(id=12, name="Palads", address="KBH", capacity=1)

    test_udsolgt_venue.reserver_booking()

    fortid = datetime.now() + timedelta(days=1)

    with pytest.raises(CapacityError) as exc_info:

        Booking(
                id=20,
                booking_number=10, 
                assigned_user=test_user, 
                assigned_venue=test_udsolgt_venue, 
                booking_date=fortid
                )

    assert exc_info.value.no_capacity == 1