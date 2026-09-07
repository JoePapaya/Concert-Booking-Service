

import pytest

from domain.concert import Concert

def test_concert_title_test():
    concertTitel = Concert(title="DJ Heartstring")


    assert concertTitel.title == "DJ Heartstring"

