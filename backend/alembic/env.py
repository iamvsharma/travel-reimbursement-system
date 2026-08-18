from logging.config import fileConfig

from alembic import context
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

from app.config import settings
from app.domain.models import *
from app.domain.models.base import Base




# =============================================================================
# ALEMBIC CONFIGURATION
# =============================================================================

config = context.config


# =============================================================================
# LOGGING
# =============================================================================

if config.config_file_name is not None:
    fileConfig(
        config.config_file_name
    )


# =============================================================================
# DATABASE URL
# =============================================================================

config.set_main_option(
    "sqlalchemy.url",
    settings.DATABASE_URL.replace(
        "%", "%%"
    ),
)


# =============================================================================
# SQLALCHEMY METADATA
# =============================================================================

target_metadata = Base.metadata


# =============================================================================
# OFFLINE MIGRATIONS
# =============================================================================

def run_migrations_offline() -> None:
    """
    Run migrations without creating a database connection.
    """

    url = config.get_main_option(
        "sqlalchemy.url"
    )

    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={
            "paramstyle": "named"
        },
        compare_type=True,
        compare_server_default=True,
    )

    with context.begin_transaction():
        context.run_migrations()


# =============================================================================
# ONLINE MIGRATIONS
# =============================================================================

def do_run_migrations(
    connection: Connection,
) -> None:
    """
    Configure Alembic using an active database connection.
    """

    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
        compare_server_default=True,
    )

    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """
    Run migrations using SQLAlchemy async engine.
    """

    connectable = async_engine_from_config(
        config.get_section(
            config.config_ini_section,
            {},
        ),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(
            do_run_migrations
        )

    await connectable.dispose()


def run_migrations_online() -> None:
    """
    Entry point for online migrations.
    """

    import asyncio

    asyncio.run(
        run_async_migrations()
    )


# =============================================================================
# ENTRY POINT
# =============================================================================

if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()