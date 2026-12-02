"""Central konfiguration læst fra miljøvariabler (12-factor app).

Hemmeligheder (DATABASE_URL, JWT_SECRET, ADMIN_PASSWORD) må aldrig ligge i kildekoden.
Lokalt læses de fra en `.env`-fil (git-ignoreret); i cloud injiceres de som secrets.
"""

import os
from dataclasses import dataclass, field
from functools import lru_cache

from dotenv import load_dotenv

load_dotenv()

_INSECURE_SECRETS = {"", "changeme", "secret", "skift-denne-hemmelige-noegle-ud"}


def _get_list(name: str, default: str = "") -> list[str]:
    raw = os.getenv(name, default)
    return [item.strip() for item in raw.split(",") if item.strip()]


@dataclass(frozen=True)
class Settings:
    environment: str = field(default_factory=lambda: os.getenv("ENVIRONMENT", "development"))
    database_url: str = field(
        default_factory=lambda: os.getenv(
            "DATABASE_URL",
            "postgresql+psycopg://postgres:postgres@localhost:5432/concert_booking_db",
        )
    )
    db_pool_size: int = field(default_factory=lambda: int(os.getenv("DB_POOL_SIZE", "5")))
    db_max_overflow: int = field(default_factory=lambda: int(os.getenv("DB_MAX_OVERFLOW", "10")))

    jwt_secret: str = field(default_factory=lambda: os.getenv("JWT_SECRET", ""))
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = field(
        default_factory=lambda: int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "15"))
    )
    refresh_token_expire_days: int = field(
        default_factory=lambda: int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))
    )
    bcrypt_rounds: int = field(default_factory=lambda: int(os.getenv("BCRYPT_ROUNDS", "12")))

    pricing_strategy: str = field(
        default_factory=lambda: os.getenv("PRICING_STRATEGY", "early_bird")
    )
    cors_origins: list[str] = field(default_factory=lambda: _get_list("CORS_ORIGINS"))

    login_rate_limit: int = field(default_factory=lambda: int(os.getenv("LOGIN_RATE_LIMIT", "5")))
    login_rate_window_seconds: int = field(
        default_factory=lambda: int(os.getenv("LOGIN_RATE_WINDOW_SECONDS", "60"))
    )

    admin_email: str | None = field(default_factory=lambda: os.getenv("ADMIN_EMAIL") or None)
    admin_password: str | None = field(default_factory=lambda: os.getenv("ADMIN_PASSWORD") or None)
    admin_name: str = field(default_factory=lambda: os.getenv("ADMIN_NAME", "Administrator"))

    @property
    def is_production(self) -> bool:
        return self.environment.lower() == "production"

    def validate(self) -> None:
        """Fail fast: nægt at starte med en usikker konfiguration."""
        if self.jwt_secret in _INSECURE_SECRETS:
            raise RuntimeError(
                "JWT_SECRET mangler eller er usikker. Sæt en tilfældig værdi, fx med: "
                'python -c "import secrets; print(secrets.token_urlsafe(64))"'
            )
        if len(self.jwt_secret) < 32:
            raise RuntimeError("JWT_SECRET skal være mindst 32 tegn lang")


@lru_cache
def get_settings() -> Settings:
    return Settings()
