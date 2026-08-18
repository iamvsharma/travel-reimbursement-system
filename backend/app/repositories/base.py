from __future__ import annotations

from typing import Generic, TypeVar

from sqlalchemy.ext.asyncio import AsyncSession


ModelT = TypeVar("ModelT")


class BaseRepository(Generic[ModelT]):
    """
    Generic base repository.

    Provides common session/transaction operations.
    Entity-specific queries belong in concrete repositories.
    """

    def __init__(
        self,
        session: AsyncSession,
    ) -> None:
        self.session = session

    async def flush(self) -> None:
        """
        Flush pending changes to the database.

        Does not commit the transaction.
        """
        await self.session.flush()

    async def commit(self) -> None:
        """
        Commit the current transaction.
        """
        await self.session.commit()

    async def rollback(self) -> None:
        """
        Roll back the current transaction.
        """
        await self.session.rollback()

    async def refresh(
        self,
        instance: ModelT,
    ) -> ModelT:
        """
        Refresh an ORM instance from the database.

        Returns the refreshed instance.
        """
        await self.session.refresh(instance)
        return instance

    async def delete(
        self,
        instance: ModelT,
    ) -> None:
        """
        Mark an ORM instance for deletion.

        The deletion is flushed but not committed.
        """
        await self.session.delete(instance)
        await self.session.flush()