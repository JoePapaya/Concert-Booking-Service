import pytest

from domain.exceptions import DomainError, EmptyNameError, InvalidEmailError
from domain.user import User
from domain.enums import UserRole



def test_empty_name_error_raise_invalid_name_attribute():
    """Sikrer at systemet kaster EmptyNameError, hvis navnet er tomt."""
    with pytest.raises(EmptyNameError) as exc_info:
        User(id = 12, name="", email="test@example.com", password="12345", role = UserRole)

    assert str(exc_info.value) == "Navnet () må ikke være tomt"


def test_create_user_with_invalid_email_raises_invalid_email_error():
    """Sikrer at InvalidEmailError kastes ved en forkert email-adresse."""
    ugyldig_email = "forkert-email.dk"
    
    with pytest.raises(InvalidEmailError) as exc_info:
        User(id = 12, name="Hans hansen", email=ugyldig_email, password="12345", role = UserRole)
        
    assert str(exc_info.value) == f"Emailen {ugyldig_email} er desværre ugyldig, prøv igen"
    assert exc_info.value.invalid_email == ugyldig_email