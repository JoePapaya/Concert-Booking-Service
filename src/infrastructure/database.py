"""SQLAlchemy engine og session-factory.

Engine oprettes "lazy" (først når den skal bruges), så unit- og API-tests med
in-memory repositories ikke kræver en database.

Skalering: hver API-instans har sin egen connection pool (pool_size + max_overflow).
Med N instanser kan der derfor maksimalt åbnes N * (pool_size + max_overflow)
forbindelser - det skal holdes under PostgreSQL's `max_connections`.
"""

from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from infrastructure.config import get_settings


class Base(DeclarativeBase):
    pass


@lru_cache
def get_engine(database_url: str | None = None) -> Engine:
    settings = get_settings()
    return create_engine(
        database_url or settings.database_url,
        pool_size=settings.db_pool_size,
        max_overflow=settings.db_max_overflow,
        pool_pre_ping=True,  # opdager døde forbindelser (fx efter DB-genstart i cloud)
        pool_recycle=1800,
    )


@lru_cache
def get_session_factory(database_url: str | None = None) -> sessionmaker[Session]:
    return sessionmaker(bind=get_engine(database_url), autoflush=False, expire_on_commit=False)
