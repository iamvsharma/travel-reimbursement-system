from __future__ import annotations

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.config import WorkerSettings


def create_session_factory(
    settings: WorkerSettings,
) -> async_sessionmaker[AsyncSession]:

    engine = create_async_engine(
        settings.database_url,

        pool_pre_ping=True,

        pool_size=5,

        max_overflow=10,

        pool_timeout=30,

        pool_recycle=1800,
    )

    return async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
        autocommit=False,
    )