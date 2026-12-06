import pytest

from application.authorization import require_can_book_for, require_can_change_role
from application.exceptions import AuthorizationError
from domain.entities.user import User
from domain.enums import UserRole
from domain.value_objects import Email, Name, PasswordHash


def user(user_id: int, role: UserRole) -> User:
    return User(user_id, Name("Test"), Email(f"u{user_id}@example.com"), PasswordHash("x"), role)


# --- require_can_book_for ---------------------------------------------------------
def test_anyone_can_book_for_themselves():
    require_can_book_for(user(1, UserRole.CUSTOMER), target_user_id=1)


def test_customer_cannot_book_for_others():
    with pytest.raises(AuthorizationError):
        require_can_book_for(user(1, UserRole.CUSTOMER), target_user_id=2)


def test_admin_can_book_for_others():
    require_can_book_for(user(1, UserRole.ADMIN), target_user_id=2)


# --- require_can_change_role ------------------------------------------------------
def test_only_admin_can_change_roles():
    with pytest.raises(AuthorizationError):
        require_can_change_role(user(1, UserRole.ORGANIZER), 2, UserRole.ADMIN)


def test_admin_can_change_other_users_role():
    require_can_change_role(user(1, UserRole.ADMIN), 2, UserRole.CUSTOMER)


def test_admin_cannot_remove_own_admin_role():
    with pytest.raises(AuthorizationError):
        require_can_change_role(user(1, UserRole.ADMIN), 1, UserRole.CUSTOMER)


def test_admin_can_keep_own_admin_role():
    require_can_change_role(user(1, UserRole.ADMIN), 1, UserRole.ADMIN)
