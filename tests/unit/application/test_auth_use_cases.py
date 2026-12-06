from datetime import timedelta

import pytest

from application.exceptions import AuthenticationError, InvalidTokenError
from application.use_cases.auth import (
    AuthenticateUseCase,
    LoginUseCase,
    LogoutUseCase,
    RefreshTokensUseCase,
)
from application.use_cases.user import (
    ChangeUserRoleUseCase,
    EnsureAdminUseCase,
    RegisterUserUseCase,
)
from domain.enums import UserRole
from domain.exceptions import EmailAlreadyExistsError
from tests.helpers import DEFAULT_PASSWORD, future


@pytest.fixture
def login(uow, hasher, token_service):
    return LoginUseCase(uow, hasher, token_service)


def test_register_hashes_password_and_forces_customer_role(uow, hasher):
    user = RegisterUserUseCase(uow, hasher).execute("Anna", "Anna@Example.com", "Kode-12345")
    assert user.role == UserRole.CUSTOMER
    assert user.email.value == "anna@example.com"
    assert user.password_hash.value != "Kode-12345"
    assert hasher.verify("Kode-12345", user.password_hash)


def test_register_rejects_duplicate_email_case_insensitive(uow, hasher):
    RegisterUserUseCase(uow, hasher).execute("Anna", "anna@example.com", "Kode-12345")
    with pytest.raises(EmailAlreadyExistsError):
        RegisterUserUseCase(uow, hasher).execute("Anna 2", "ANNA@example.com", "Kode-12345")


def test_login_returns_tokens_that_authenticate(uow, make_user, login, token_service):
    user = make_user(email="kunde@example.com")
    pair = login.execute("KUNDE@example.com", DEFAULT_PASSWORD)

    assert AuthenticateUseCase(uow, token_service).execute(pair.access_token) == user
    assert pair.expires_in > 0


@pytest.mark.parametrize(
    ("email", "password"),
    [("kunde@example.com", "forkert-kode-1"), ("findes.ikke@example.com", DEFAULT_PASSWORD)],
)
def test_login_failures_give_same_generic_error(make_user, login, email, password):
    make_user(email="kunde@example.com")
    with pytest.raises(AuthenticationError) as exc_info:
        login.execute(email, password)
    assert str(exc_info.value) == "Ugyldig e-mail eller adgangskode"


def test_refresh_token_cannot_be_used_as_access_token(uow, make_user, login, token_service):
    make_user(email="kunde@example.com")
    pair = login.execute("kunde@example.com", DEFAULT_PASSWORD)
    with pytest.raises(InvalidTokenError):
        AuthenticateUseCase(uow, token_service).execute(pair.refresh_token)


def test_refresh_rotates_token_and_detects_reuse(uow, make_user, login, token_service):
    make_user(email="kunde@example.com")
    first = login.execute("kunde@example.com", DEFAULT_PASSWORD)
    refresh = RefreshTokensUseCase(uow, token_service)

    second = refresh.execute(first.refresh_token)
    assert second.refresh_token != first.refresh_token

    # Genbrug af det gamle token -> afvises OG alle sessioner lukkes (også det nye token).
    with pytest.raises(InvalidTokenError):
        refresh.execute(first.refresh_token)
    with pytest.raises(InvalidTokenError):
        refresh.execute(second.refresh_token)


def test_expired_refresh_token_is_rejected(uow, make_user, login, token_service):
    make_user(email="kunde@example.com")
    pair = login.execute("kunde@example.com", DEFAULT_PASSWORD)
    late_clock = lambda: future(days=8)  # noqa: E731
    with pytest.raises(InvalidTokenError):
        RefreshTokensUseCase(uow, token_service, clock=late_clock).execute(pair.refresh_token)


def test_logout_revokes_refresh_token(uow, make_user, login, token_service):
    make_user(email="kunde@example.com")
    pair = login.execute("kunde@example.com", DEFAULT_PASSWORD)
    LogoutUseCase(uow, token_service).execute(pair.refresh_token)
    with pytest.raises(InvalidTokenError):
        RefreshTokensUseCase(uow, token_service).execute(pair.refresh_token)


def test_logout_with_garbage_token_is_idempotent(uow, token_service):
    LogoutUseCase(uow, token_service).execute("ikke-et-token")


def test_role_change_revokes_existing_sessions(uow, make_user, login, token_service):
    admin = make_user(UserRole.ADMIN)
    customer = make_user(email="kunde@example.com")
    pair = login.execute("kunde@example.com", DEFAULT_PASSWORD)

    ChangeUserRoleUseCase(uow).execute(admin, customer.id, UserRole.ORGANIZER)
    assert uow.users.get(customer.id).role == UserRole.ORGANIZER
    with pytest.raises(InvalidTokenError):
        RefreshTokensUseCase(uow, token_service).execute(pair.refresh_token)


def test_ensure_admin_is_idempotent_and_promotes_existing_user(uow, hasher, make_user):
    existing = make_user(email="boss@example.com")
    admin = EnsureAdminUseCase(uow, hasher).execute("Boss", "boss@example.com", "Kode-12345")
    assert admin.id == existing.id
    assert uow.users.get(existing.id).role == UserRole.ADMIN
    EnsureAdminUseCase(uow, hasher).execute("Boss", "boss@example.com", "Kode-12345")
    assert len(uow.users.list()) == 1


def test_access_token_expiry(token_service):
    issued = token_service.create_access_token(1, UserRole.CUSTOMER)
    assert timedelta(minutes=14) < issued.expires_at - future(days=0) <= timedelta(minutes=15)
