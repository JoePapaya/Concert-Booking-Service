"""Fixtures til database-integrationstests mod en rigtig PostgreSQL.

Testene køres kun når TEST_DATABASE_URL er sat, fx:
    docker compose up -d db
    TEST_DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/concert_booking_test

Skemaet oprettes med Alembic (så migrationerne også testes), og alle tabeller tømmes
mellem hver test, så testene er uafhængige.
"""

import os
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

from api.container import Container
from domain.strategies.pris_beregner_strategi import StandardPrisStrategi
from infrastructure.config import get_settings
from infrastructure.unit_of_work import SqlAlchemyUnitOfWork

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")
ROOT = Path(__file__).resolve().parents[3]


def pytest_collection_modifyitems(config, items):
    for item in items:
        if Path(str(item.fspath)).is_relative_to(Path(__file__).parent):
            item.add_marker(pytest.mark.db)
            if not TEST_DATABASE_URL:
                item.add_marker(pytest.mark.skip(reason="TEST_DATABASE_URL er ikke sat"))


@pytest.fixture(scope="session")
def engine():
    from alembic.config import Config

    from alembic import command

    os.environ["DATABASE_URL"] = TEST_DATABASE_URL
    get_settings.cache_clear()

    cfg = Config(str(ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(ROOT / "alembic"))
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")

    engine = create_engine(TEST_DATABASE_URL, pool_size=20, max_overflow=0)
    yield engine
    engine.dispose()


@pytest.fixture
def session_factory(engine):
    with engine.begin() as conn:
        conn.execute(
            text(
                "TRUNCATE refresh_tokens, bookings, events, users, venues RESTART IDENTITY CASCADE"
            )
        )
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


@pytest.fixture
def pg_uow(session_factory):
    return SqlAlchemyUnitOfWork(session_factory)


@pytest.fixture
def pg_container(session_factory, hasher, token_service, settings, container) -> Container:
    def health_check():
        with session_factory() as s:
            s.execute(text("SELECT 1"))

    return Container(
        settings=settings,
        uow_factory=lambda: SqlAlchemyUnitOfWork(session_factory),
        password_hasher=hasher,
        token_service=token_service,
        pricing_strategy=StandardPrisStrategi(),
        login_limiter=container.login_limiter,
        health_check=health_check,
    )
