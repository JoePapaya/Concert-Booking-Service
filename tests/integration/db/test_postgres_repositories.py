from datetime import timedelta
from decimal import Decimal

import pytest
from sqlalchemy import text

from domain.entities.booking import Booking
from domain.entities.user import User
from domain.enums import BookingStatus, UserRole
from domain.exceptions import EventNotFoundError, VenueNotFoundError
from domain.value_objects import (
    BookingNumber,
    Email,
    Name,
    PasswordHash,
    TicketPrice,
    TicketQuantity,
)
from infrastructure.exceptions import PersistenceConflictError
from tests.helpers import future, make_event, make_venue


def add_user(uow, email="kunde@example.com", role=UserRole.CUSTOMER) -> User:
    with uow:
        user = uow.users.add(User(None, Name("Kunde"), Email(email), PasswordHash("hash"), role))
        uow.commit()
        return user


def add_venue_and_event(uow, capacity=100, start=None):
    with uow:
        venue = uow.venues.add(make_venue(capacity=capacity))
        event = uow.events.add(make_event(venue_id=venue.id, capacity=capacity, start=start))
        uow.commit()
        return venue, event


def test_venue_roundtrip(pg_uow):
    with pg_uow:
        venue = pg_uow.venues.add(make_venue(name="Royal Arena", capacity=16000))
        pg_uow.commit()

    with pg_uow:
        loaded = pg_uow.venues.get(venue.id)
        assert loaded.name == "Royal Arena"
        loaded.update("Royal Arena", "Hannemanns Allé 18", 15000)
        pg_uow.venues.update(loaded)
        pg_uow.commit()

    with pg_uow:
        assert pg_uow.venues.get(venue.id).capacity == 15000
        pg_uow.venues.delete(venue.id)
        pg_uow.commit()

    with pg_uow, pytest.raises(VenueNotFoundError):
        pg_uow.venues.get(venue.id)


def test_event_roundtrip_keeps_timezone_and_decimal(pg_uow):
    _, event = add_venue_and_event(pg_uow)
    with pg_uow:
        loaded = pg_uow.events.get(event.id)
    assert loaded.start_time == event.start_time
    assert loaded.start_time.tzinfo is not None
    assert loaded.ticket_price.amount == Decimal("500.00")


def test_uncommitted_changes_are_rolled_back(pg_uow):
    with pg_uow:
        pg_uow.venues.add(make_venue())
        # ingen commit -> rollback ved exit
    with pg_uow:
        assert pg_uow.venues.list() == []


def test_exception_inside_unit_of_work_rolls_back_everything(pg_uow):
    _, event = add_venue_and_event(pg_uow, capacity=10)
    with pytest.raises(RuntimeError), pg_uow:
        e = pg_uow.events.get_for_update(event.id)
        e.reserve_tickets(5)
        pg_uow.events.update(e)
        raise RuntimeError("noget gik galt midt i transaktionen")
    with pg_uow:
        assert pg_uow.events.get(event.id).tickets_sold == 0


def test_find_in_window_uses_sql_interval_overlap(pg_uow):
    start = future(days=10)
    venue, event = add_venue_and_event(pg_uow, start=start)
    with pg_uow:
        ev = pg_uow.events
        assert [
            e.id
            for e in ev.find_in_window(
                venue.id, start + timedelta(hours=1), start + timedelta(hours=5)
            )
        ] == [event.id]
        assert (
            ev.find_in_window(venue.id, start + timedelta(hours=3), start + timedelta(hours=4))
            == []
        )
        assert (
            ev.find_in_window(venue.id, start, start + timedelta(hours=1), exclude_id=event.id)
            == []
        )


def test_overlap_query_can_use_composite_index(pg_uow, engine):
    venue, _ = add_venue_and_event(pg_uow)
    with engine.connect() as conn:
        conn.execute(text("SET enable_seqscan = off"))
        plan = "\n".join(
            row[0]
            for row in conn.execute(
                text(
                    "EXPLAIN SELECT * FROM events WHERE venue_id = :v "
                    "AND start_time < now() + interval '40 days' AND end_time > now()"
                ),
                {"v": venue.id},
            )
        )
    assert "ix_events_venue_start" in plan


def test_booking_roundtrip_and_queries(pg_uow):
    user = add_user(pg_uow)
    venue, event = add_venue_and_event(pg_uow)
    with pg_uow:
        booking = pg_uow.bookings.add(
            Booking(
                None,
                BookingNumber("BK-TEST0001"),
                event.id,
                user.id,
                TicketQuantity(2),
                TicketPrice(Decimal("250")),
                future(days=0),
            )
        )
        pg_uow.commit()

    with pg_uow:
        assert pg_uow.bookings.find_active(user.id, event.id).id == booking.id
        assert pg_uow.bookings.has_active_for_event(event.id)
        loaded = pg_uow.bookings.get(booking.id)
        loaded.cancel(pg_uow.events.get(event.id), future(days=0))
        pg_uow.bookings.update(loaded)
        pg_uow.commit()

    with pg_uow:
        assert pg_uow.bookings.get(booking.id).status == BookingStatus.CANCELLED
        assert pg_uow.bookings.find_active(user.id, event.id) is None
        assert [b.id for b in pg_uow.bookings.list(user_id=user.id)] == [booking.id]


def test_database_enforces_single_active_booking_per_user_and_event(pg_uow):
    """Partielt unikt indeks: sidste forsvarslinje hvis applikationstjekket omgås."""
    user = add_user(pg_uow)
    venue, event = add_venue_and_event(pg_uow)

    def booking(number):
        return Booking(
            None,
            BookingNumber(number),
            event.id,
            user.id,
            TicketQuantity(1),
            TicketPrice(Decimal(1)),
            future(days=0),
        )

    with pg_uow:
        pg_uow.bookings.add(booking("BK-A"))
        pg_uow.commit()
    with pytest.raises(PersistenceConflictError), pg_uow:
        pg_uow.bookings.add(booking("BK-B"))
        pg_uow.commit()


def test_database_check_constraint_prevents_overselling(engine, pg_uow):
    _, event = add_venue_and_event(pg_uow, capacity=10)
    with pytest.raises(Exception, match="ck_events_tickets_sold"), engine.begin() as conn:
        conn.execute(text("UPDATE events SET tickets_sold = 11 WHERE id = :id"), {"id": event.id})


def test_unique_email_constraint(pg_uow):
    add_user(pg_uow, email="dup@example.com")
    with pytest.raises(PersistenceConflictError):
        add_user(pg_uow, email="dup@example.com")


def test_refresh_token_repository(pg_uow):
    from application.ports import RefreshTokenRecord

    user = add_user(pg_uow)
    with pg_uow:
        pg_uow.refresh_tokens.add(RefreshTokenRecord("jti-1", user.id, future(days=7)))
        pg_uow.refresh_tokens.add(RefreshTokenRecord("jti-2", user.id, future(days=7)))
        pg_uow.commit()
    with pg_uow:
        pg_uow.refresh_tokens.revoke("jti-1")
        pg_uow.commit()
    with pg_uow:
        assert pg_uow.refresh_tokens.get("jti-1").revoked
        assert not pg_uow.refresh_tokens.get("jti-2").revoked
        pg_uow.refresh_tokens.revoke_all_for_user(user.id)
        pg_uow.commit()
    with pg_uow:
        assert pg_uow.refresh_tokens.get("jti-2").revoked
        assert pg_uow.refresh_tokens.get("findes-ikke") is None


def test_get_unknown_event_raises_domain_error(pg_uow):
    with pg_uow, pytest.raises(EventNotFoundError):
        pg_uow.events.get(424242)
