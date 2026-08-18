from __future__ import annotations

from collections.abc import AsyncGenerator

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.config import settings


# =============================================================================
# DATABASE ENGINE
# =============================================================================

engine: AsyncEngine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    pool_size=10,
    max_overflow=20,
    pool_pre_ping=True,
)


# =============================================================================
# SESSION FACTORY
# =============================================================================

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


# =============================================================================
# FASTAPI DATABASE DEPENDENCY
# =============================================================================

async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Provide one SQLAlchemy AsyncSession per request.

    Transaction ownership:
        - Successful request -> COMMIT
        - Failed request -> ROLLBACK

    The service/repository layers should NOT call commit()
    or session.begin() for individual operations.
    """

    async with AsyncSessionLocal() as session:
        try:
            yield session

            await session.commit()

        except Exception:
            await session.rollback()
            raise


# =============================================================================
# POSTGRESQL HEALTH CHECK
# =============================================================================

async def check_postgres() -> bool:
    """
    Verify that PostgreSQL is reachable and accepting queries.

    Returns:
        True  -> PostgreSQL is healthy.
        False -> PostgreSQL is unavailable.
    """

    try:
        async with engine.connect() as connection:
            await connection.execute(text("SELECT 1"))

        return True

    except Exception:
        return False


# =============================================================================
# DATABASE SHUTDOWN
# =============================================================================

async def close_database() -> None:
    """
    Dispose the SQLAlchemy connection pool.

    This should be called during application shutdown.
    """

    await engine.dispose()