import sys
from logging.config import fileConfig
from pathlib import Path

from sqlalchemy import engine_from_config, pool, text

from alembic import context

# Tilføj 'src'-mappen til Python path, så den kan finde 'infrastructure'
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import infrastructure.orm_models  # noqa: E402,F401  (registrerer alle modeller på Base)
from infrastructure.config import get_settings  # noqa: E402
from infrastructure.database import Base  # noqa: E402

config = context.config

# Database-URL'en læses fra miljøet (DATABASE_URL) - aldrig fra alembic.ini.
config.set_main_option("sqlalchemy.url", get_settings().database_url.replace("%", "%%"))

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata
MIGRATION_LOCK_KEY = 7_204_311  # vilkårlig, men fast nøgle for denne applikation


def run_migrations_offline() -> None:
    """Generér SQL uden at forbinde til databasen (`alembic upgrade head --sql`)."""
    context.configure(
        url=config.get_main_option("sqlalchemy.url"),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        if connection.dialect.name == "postgresql":
            # Advisory lock: hvis flere API-replikaer starter samtidig, venter de på
            # hinanden i stedet for at køre de samme migrationer parallelt.
            connection.execute(text("SELECT pg_advisory_lock(:key)"), {"key": MIGRATION_LOCK_KEY})
            connection.commit()
        try:
            context.configure(
                connection=connection, target_metadata=target_metadata, compare_type=True
            )
            with context.begin_transaction():
                context.run_migrations()
        finally:
            if connection.dialect.name == "postgresql":
                connection.execute(
                    text("SELECT pg_advisory_unlock(:key)"), {"key": MIGRATION_LOCK_KEY}
                )
                connection.commit()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
