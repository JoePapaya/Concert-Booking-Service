from dataclasses import FrozenInstanceError
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest

from domain.exceptions import (
    DomainValidationError,
    EmptyNameError,
    InvalidBookingNumberError,
    InvalidEmailError,
    InvalidPriceError,
    InvalidQuantityError,
    InvalidTimeRangeError,
    WeakPasswordError,
)
from domain.value_objects import (
    MAX_TICKETS_PER_BOOKING,
    BookingNumber,
    Email,
    Name,
    Password,
    PasswordHash,
    TicketPrice,
    TicketQuantity,
    TimeSlot,
)

T0 = datetime(2027, 6, 1, 20, 0, tzinfo=UTC)


def slot(start_h: float, end_h: float) -> TimeSlot:
    return TimeSlot(T0 + timedelta(hours=start_h), T0 + timedelta(hours=end_h))


def test_ticket_price_is_immutable():
    price = TicketPrice(100)
    with pytest.raises(FrozenInstanceError):
        price.amount = Decimal(1)


def test_ticket_price_cannot_be_negative():
    with pytest.raises(InvalidPriceError):
        TicketPrice(-1)


def test_ticket_price_uses_exact_decimal_arithmetic():
    # 0.1 + 0.2 er ikke 0.3 med float - men det er det med Decimal.
    assert TicketPrice(0.1).amount + TicketPrice(0.2).amount == Decimal("0.30")


def test_value_objects_have_structural_equality():
    assert TicketPrice(100) == TicketPrice(Decimal("100.00"))
    assert TicketPrice(100) != TicketPrice(100, currency="EUR")


def test_time_slot_requires_end_after_start():
    with pytest.raises(InvalidTimeRangeError):
        slot(2, 1)


def test_naive_datetimes_are_interpreted_as_utc():
    naive = TimeSlot(datetime(2027, 1, 1, 10), datetime(2027, 1, 1, 12))
    assert naive.start.tzinfo == UTC


@pytest.mark.parametrize(
    ("a", "b", "expected"),
    [
        ((0, 3), (1, 2), True),  # b inde i a
        ((0, 3), (2, 5), True),  # delvist overlap
        ((0, 3), (3, 5), False),  # rører kun hinanden (halvåbent interval)
        ((0, 3), (4, 5), False),  # helt adskilt
        ((2, 5), (0, 3), True),  # symmetrisk
    ],
)
def test_time_slot_overlap(a, b, expected):
    assert slot(*a).overlaps(slot(*b)) is expected
    assert slot(*b).overlaps(slot(*a)) is expected


# --- Name ---------------------------------------------------------------------
@pytest.mark.parametrize("tomt_navn", ["", "   "])
def test_name_cannot_be_empty(tomt_navn):
    with pytest.raises(EmptyNameError) as exc_info:
        Name(tomt_navn)
    assert str(exc_info.value) == f"Navnet ({tomt_navn}) må ikke være tomt"


def test_name_is_stripped():
    assert Name("  Anders  ").value == "Anders"


# --- Email --------------------------------------------------------------------
@pytest.mark.parametrize(
    "ugyldig_email", ["forkert-email.dk", "a@b", "@example.com", "a b@c.dk", ""]
)
def test_invalid_email_raises_invalid_email_error(ugyldig_email):
    with pytest.raises(InvalidEmailError) as exc_info:
        Email(ugyldig_email)
    assert str(exc_info.value) == f"Emailen {ugyldig_email} er desværre ugyldig, prøv igen"
    assert exc_info.value.invalid_email == ugyldig_email


def test_email_is_normalized_to_lowercase():
    assert Email("  Anders@Fog.DK ").value == "anders@fog.dk"


def test_emails_with_different_casing_are_equal():
    assert Email("Anders@Fog.dk") == Email("anders@fog.DK")


def test_email_normalize_does_not_validate():
    # Bruges ved login: en ugyldig e-mail skal blot normaliseres og give "ikke fundet".
    assert Email.normalize("  IKKE-EN-EMAIL ") == "ikke-en-email"


def test_email_is_immutable():
    email = Email("a@b.dk")
    with pytest.raises(FrozenInstanceError):
        email.value = "c@d.dk"


# --- Password -----------------------------------------------------------------
@pytest.mark.parametrize("svag", ["", "kort1", "kunbogstaver", "12345678"])
def test_weak_password_is_rejected(svag):
    with pytest.raises(WeakPasswordError):
        Password(svag)


def test_valid_password_is_accepted():
    assert Password("Sikker-kode-123").value == "Sikker-kode-123"


def test_weak_password_error_does_not_contain_the_password():
    with pytest.raises(WeakPasswordError) as exc_info:
        Password("hemmelig")
    assert "hemmelig" not in str(exc_info.value)


def test_password_repr_hides_value():
    password = Password("Sikker-kode-123")
    assert "Sikker" not in repr(password)
    assert "Sikker" not in f"{password}"


# --- PasswordHash -------------------------------------------------------------
def test_password_hash_cannot_be_empty():
    with pytest.raises(DomainValidationError):
        PasswordHash("")


def test_password_hash_repr_hides_value():
    assert "hemmelig" not in repr(PasswordHash("$2b$12$hemmelig"))


# --- TicketQuantity -----------------------------------------------------------
@pytest.mark.parametrize("quantity", [0, -1, MAX_TICKETS_PER_BOOKING + 1])
def test_invalid_ticket_quantity_is_rejected(quantity):
    with pytest.raises(InvalidQuantityError):
        TicketQuantity(quantity)


@pytest.mark.parametrize("quantity", [1, MAX_TICKETS_PER_BOOKING])
def test_ticket_quantity_boundaries_are_allowed(quantity):
    assert TicketQuantity(quantity).value == quantity


# --- BookingNumber ------------------------------------------------------------
@pytest.mark.parametrize("ugyldigt", ["", "BK-", "bk-1234", "AB-1234", "BK-12 34"])
def test_invalid_booking_number_is_rejected(ugyldigt):
    with pytest.raises(InvalidBookingNumberError):
        BookingNumber(ugyldigt)


def test_generated_booking_numbers_are_valid_and_unique():
    numbers = {BookingNumber.generate() for _ in range(1000)}
    assert len(numbers) == 1000
    assert all(len(n.value) == len("BK-") + 8 for n in numbers)
