"""Samtidighed: mange brugere forsøger at købe de sidste billetter på samme tid.

Uden låsning kunne to transaktioner begge læse "1 billet tilbage" og begge sælge den
(lost update / race condition). `SELECT ... FOR UPDATE` på event-rækken serialiserer
bookingerne, så præcis `capacity` bookinger lykkes.
"""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier

from application.use_cases.booking import CreateBookingUseCase
from application.use_cases.event import CreateEventUseCase, EventData
from domain.booking_factory import BookingFactory
from domain.entities.user import User
from domain.enums import UserRole
from domain.exceptions import SoldOutError, VenueUnavailableError
from domain.strategies.pris_beregner_strategi import StandardPrisStrategi
from domain.value_objects import Email, Name, PasswordHash
from infrastructure.unit_of_work import SqlAlchemyUnitOfWork
from tests.helpers import future, make_event, make_venue

CAPACITY = 3
BUYERS = 15


def test_concurrent_bookings_never_oversell(session_factory):
    setup = SqlAlchemyUnitOfWork(session_factory)
    with setup:
        venue = setup.venues.add(make_venue(capacity=100))
        event = setup.events.add(make_event(venue_id=venue.id, capacity=CAPACITY))
        users = [
            setup.users.add(
                User(None, Name(f"K{i}"), Email(f"k{i}@example.com"), PasswordHash("hash"))
            )
            for i in range(BUYERS)
        ]
        setup.commit()

    barrier = Barrier(BUYERS)

    def buy(user):
        use_case = CreateBookingUseCase(
            SqlAlchemyUnitOfWork(session_factory), BookingFactory(StandardPrisStrategi())
        )
        barrier.wait()  # alle tråde starter samtidig
        try:
            use_case.execute(user, event.id, quantity=1)
            return "ok"
        except SoldOutError:
            return "sold_out"

    with ThreadPoolExecutor(max_workers=BUYERS) as pool:
        results = list(pool.map(buy, users))

    assert results.count("ok") == CAPACITY
    assert results.count("sold_out") == BUYERS - CAPACITY

    with setup:
        assert setup.events.get(event.id).tickets_sold == CAPACITY
        assert len(setup.bookings.list()) == CAPACITY


def test_concurrent_overlapping_events_on_same_venue(session_factory):
    """Flere arrangører opretter samtidig events i samme tidsrum på samme venue:
    venue-låsen sikrer at kun ét af dem lykkes."""
    setup = SqlAlchemyUnitOfWork(session_factory)
    with setup:
        venue = setup.venues.add(make_venue(capacity=100))
        organizers = [
            setup.users.add(
                User(
                    None,
                    Name(f"O{i}"),
                    Email(f"o{i}@example.com"),
                    PasswordHash("hash"),
                    UserRole.ORGANIZER,
                )
            )
            for i in range(8)
        ]
        setup.commit()

    start = future(days=30)
    barrier = Barrier(len(organizers))

    def create(organizer):
        use_case = CreateEventUseCase(SqlAlchemyUnitOfWork(session_factory))
        data = EventData("Koncert", "", venue.id, start, start + timedelta(hours=3), 100)
        barrier.wait()
        try:
            use_case.execute(organizer, data)
            return "ok"
        except VenueUnavailableError:
            return "conflict"

    with ThreadPoolExecutor(max_workers=len(organizers)) as pool:
        results = list(pool.map(create, organizers))

    assert results.count("ok") == 1
    with setup:
        assert len(setup.events.list(venue_id=venue.id)) == 1
