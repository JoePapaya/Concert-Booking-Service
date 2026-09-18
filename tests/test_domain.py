

import pytest

from domain.concert import Event

def test_event_title_test():
    event = Event(title="DJ Heartstring")


    assert event.title == "DJ Heartstring"

