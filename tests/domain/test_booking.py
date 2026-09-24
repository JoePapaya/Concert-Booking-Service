import pytest
from datetime import datetime, timedelta

from domain.exceptions import PastDateError, CapacityError

from domain.booking import Booking
from domain.user import User
from domain.venue import Venue

def test_past_date_error():
    """Sikrer at man ikke kan booke i datiden"""
    test_user = User(name="Johannes", email="testmail@noget.dk")
    test_venue = Venue(name="palads", address="København", capacity=10)
    datid = datetime.now() - timedelta(hours=5)
    with pytest.raises(PastDateError) as exc_info:

        Booking(booking_number=10, 
                assigned_user=test_user, 
                assigned_venue=test_venue, 
                booking_date=datid
                )
    
    formatteret_datid = datid.strftime("%Y-%m-%d %H:%M")
    assert exc_info.value.past_date == datid
    assert formatteret_datid in str(exc_info.value)


def test_no_capacity_booking():
    """Sikrer at man ikke kan booke hvis der ikke er capacitet på venue"""
    test_user = User(name="Johannes", email="testmail@noget.dk")
    test_udsolgt_venue = Venue(name="palads", address="København", capacity=1)

    test_udsolgt_venue.reserver_booking()

    fortid = datetime.now() + timedelta(days=1)

    with pytest.raises(CapacityError) as exc_info:

        Booking(booking_number=10, 
                assigned_user=test_user, 
                assigned_venue=test_udsolgt_venue, 
                booking_date=fortid
                )

    assert exc_info.value.no_capacity == 1