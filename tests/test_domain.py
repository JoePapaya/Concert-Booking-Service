

import pytest

from domain.event import Event

def test_event_title_test():
    event = Event(title="DJ Heartstring")


    assert event.title == "DJ Heartstring"

