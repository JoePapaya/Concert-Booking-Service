from domain.entities.user import User
from domain.enums import UserRole
from domain.value_objects import Email, Name, PasswordHash


def make_user(**overrides) -> User:
    fields = {
        "id": 1,
        "name": Name("Anders"),
        "email": Email("a@b.dk"),
        "password_hash": PasswordHash("x"),
    }
    fields.update(overrides)
    return User(**fields)


def test_user_holds_value_objects():
    user = make_user(name=Name("  Anders "), email=Email("  Anders@Fog.DK "))
    assert user.name == Name("Anders")
    assert user.email.value == "anders@fog.dk"


def test_default_role_is_customer_and_can_be_changed():
    user = make_user()
    assert user.role == UserRole.CUSTOMER
    user.change_role(UserRole.ORGANIZER)
    assert user.role == UserRole.ORGANIZER


def test_update_replaces_name_and_email():
    user = make_user()
    user.update(Name("Bente"), Email("bente@example.com"))
    assert user.name.value == "Bente"
    assert user.email.value == "bente@example.com"


def test_users_are_equal_by_id_not_by_values():
    assert make_user(id=1) == make_user(id=1, name=Name("En anden"))
    assert make_user(id=1) != make_user(id=2)


def test_repr_does_not_leak_password_hash():
    user = make_user(password_hash=PasswordHash("$2b$12$hemmelig"))
    assert "hemmelig" not in repr(user)
