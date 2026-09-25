
import pytest
from datetime import datetime, timedelta
from domain.event import Event

import pytest
from datetime import datetime, timedelta
from domain.event import Event

def test_should_create_event_with_correct_attributes():
    # Laver test data og sætter det op
    event_id = 1
    title = "DJ Heartstring"
    description = "Eurodance live i København"
    venue_id = 10
    start_time = datetime.now() + timedelta(days=30)  # En dato i fremtiden
    ticket_price = 250
    capacity = 500

    # Her oprettes selve eventet
    event = Event(
        id=event_id,
        title=title,
        description=description,
        venue_id=venue_id,
        start_time=start_time,
        ticket_price=ticket_price,
        capacity=capacity
    )

    # Her tjekkes det igennem at event objektet er blevet oprettet korrekt
    assert event.id == event_id
    assert event.title == "DJ Heartstring"
    assert event.description == description
    assert event.venue_id == venue_id
    assert event.start_time == start_time
    assert event.ticket_price == ticket_price
    assert event.available_tickets == 500  # Tjekker at tilgængelige billetter matcher kapacitet fra start
