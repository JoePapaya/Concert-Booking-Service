import pytest

from domain.entities.user import User
from domain.enums import UserRole
from domain.exceptions import EmptyNameError, InvalidEmailError


def test_empty_name_error_raise_invalid_name_attribute():
    """Sikrer at systemet kaster EmptyNameError, hvis navnet er tomt."""
    with pytest.raises(EmptyNameError) as exc_info:
        User(id=12, name="", email="test@example.com", password_hash="x", role=UserRole.CUSTOMER)

    assert str(exc_info.value) == "Navnet () må ikke være tomt"


@pytest.mark.parametrize("ugyldig_email", ["forkert-email.dk", "a@b", "@example.com", "a b@c.dk"])
def test_create_user_with_invalid_email_raises_invalid_email_error(ugyldig_email):
    with pytest.raises(InvalidEmailError) as exc_info:
        User(id=12, name="Hans Hansen", email=ugyldig_email, password_hash="x")

    assert str(exc_info.value) == f"Emailen {ugyldig_email} er desværre ugyldig, prøv igen"
    assert exc_info.value.invalid_email == ugyldig_email


def test_email_is_normalized_to_lowercase():
    user = User(id=1, name="Anders", email="  Anders@Fog.DK ", password_hash="x")
    assert user.email == "anders@fog.dk"


def test_default_role_is_customer_and_can_be_changed():
    user = User(id=1, name="Anders", email="a@b.dk", password_hash="x")
    assert user.role == UserRole.CUSTOMER
    user.change_role(UserRole.ORGANIZER)
    assert user.role == UserRole.ORGANIZER


def test_repr_does_not_leak_password_hash():
    user = User(id=1, name="Anders", email="a@b.dk", password_hash="$2b$12$hemmelig")
    assert "hemmelig" not in repr(user)
