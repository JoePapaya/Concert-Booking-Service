"""Fælles fixtures.

Unit- og API-tests kører mod en InMemoryUnitOfWork, så de er hurtige og ikke kræver
en database. Database-tests ligger i tests/integration/db og har egne fixtures.
"""

import pytest
from fastapi.testclient import TestClient

from api.app import create_app
from api.container import Container
from domain.entities.user import User
from domain.enums import UserRole
from domain.strategies.pris_beregner_strategi import StandardPrisStrategi
from domain.value_objects import Email, Name, Password
from infrastructure.config import Settings
from infrastructure.sikkerhed.jwt_token import JwtTokenService
from infrastructure.sikkerhed.password_hasher import BcryptPasswordHasher
from infrastructure.sikkerhed.rate_limiter import SlidingWindowRateLimiter
from infrastructure.unit_of_work import InMemoryUnitOfWork
from tests.helpers import DEFAULT_PASSWORD

TEST_SECRET = "test-secret-" + "x" * 40


@pytest.fixture
def uow() -> InMemoryUnitOfWork:
    return InMemoryUnitOfWork()


@pytest.fixture(scope="session")
def hasher() -> BcryptPasswordHasher:
    return BcryptPasswordHasher(rounds=4)  # lav cost = hurtige tests


@pytest.fixture
def token_service() -> JwtTokenService:
    return JwtTokenService(TEST_SECRET)


@pytest.fixture
def make_user(uow, hasher):
    counter = {"n": 0}

    def _make(
        role: UserRole = UserRole.CUSTOMER,
        email: str | None = None,
        password: str = DEFAULT_PASSWORD,
    ) -> User:
        counter["n"] += 1
        email = email or f"user{counter['n']}-{role.value}@example.com"
        return uow.users.add(
            User(
                None,
                Name(f"Test {role.value}"),
                Email(email),
                hasher.hash(Password(password)),
                role,
            )
        )

    return _make


@pytest.fixture
def settings() -> Settings:
    return Settings(
        environment="test",
        jwt_secret=TEST_SECRET,
        login_rate_limit=5,
        login_rate_window_seconds=60,
        admin_email=None,
        admin_password=None,
    )


@pytest.fixture
def container(uow, hasher, token_service, settings) -> Container:
    return Container(
        settings=settings,
        uow_factory=lambda: uow,
        password_hasher=hasher,
        token_service=token_service,
        pricing_strategy=StandardPrisStrategi(),
        login_limiter=SlidingWindowRateLimiter(
            settings.login_rate_limit, settings.login_rate_window_seconds
        ),
    )


@pytest.fixture
def client(container):
    with TestClient(create_app(container)) as c:
        yield c


@pytest.fixture
def auth_headers(make_user, token_service):
    """Returnerer (headers, user) for en ny bruger med den givne rolle."""

    def _headers(role: UserRole = UserRole.CUSTOMER):
        user = make_user(role)
        token = token_service.create_access_token(user.id, user.role).token
        return {"Authorization": f"Bearer {token}"}, user

    return _headers
