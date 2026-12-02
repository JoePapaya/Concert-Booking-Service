"""Composition root: her "sættes applikationen sammen" (Dependency Injection).

Containeren er det eneste sted, der ved hvilke konkrete implementeringer der bruges.
I produktion: PostgreSQL + bcrypt + JWT. I tests: in-memory Unit of Work og hurtig bcrypt.
"""

from collections.abc import Callable
from dataclasses import dataclass, field

from sqlalchemy import text

from application.ports import PasswordHasher, TokenService
from application.unit_of_work import UnitOfWork
from domain.booking_factory import BookingFactory
from domain.clock import Clock, utc_now
from domain.strategies.pris_beregner_strategi import PrisBeregningStrategi, vaelg_pris_strategi
from infrastructure.config import Settings, get_settings
from infrastructure.sikkerhed.jwt_token import JwtTokenService
from infrastructure.sikkerhed.password_hasher import BcryptPasswordHasher
from infrastructure.sikkerhed.rate_limiter import SlidingWindowRateLimiter


@dataclass
class Container:
    settings: Settings
    uow_factory: Callable[[], UnitOfWork]
    password_hasher: PasswordHasher
    token_service: TokenService
    pricing_strategy: PrisBeregningStrategi
    login_limiter: SlidingWindowRateLimiter
    clock: Clock = utc_now
    health_check: Callable[[], None] = field(default=lambda: None)

    @property
    def booking_factory(self) -> BookingFactory:
        return BookingFactory(self.pricing_strategy, clock=self.clock)


def build_production_container(settings: Settings | None = None) -> Container:
    from infrastructure.database import get_engine, get_session_factory
    from infrastructure.unit_of_work import SqlAlchemyUnitOfWork

    settings = settings or get_settings()
    settings.validate()
    session_factory = get_session_factory(settings.database_url)

    def db_health_check() -> None:
        with get_engine(settings.database_url).connect() as connection:
            connection.execute(text("SELECT 1"))

    return Container(
        settings=settings,
        uow_factory=lambda: SqlAlchemyUnitOfWork(session_factory),
        password_hasher=BcryptPasswordHasher(rounds=settings.bcrypt_rounds),
        token_service=JwtTokenService(
            settings.jwt_secret,
            settings.jwt_algorithm,
            settings.access_token_expire_minutes,
            settings.refresh_token_expire_days,
        ),
        pricing_strategy=vaelg_pris_strategi(settings.pricing_strategy),
        login_limiter=SlidingWindowRateLimiter(
            settings.login_rate_limit, settings.login_rate_window_seconds
        ),
        health_check=db_health_check,
    )
