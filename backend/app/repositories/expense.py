from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.domain.models.expense import ExpenseModel
from app.repositories.base import BaseRepository


class ExpenseRepository(BaseRepository[ExpenseModel]):
    """
    Repository responsible for Expense persistence and queries.

    Business rules belong to ExpenseService.
    This repository only handles database operations.
    """

    def __init__(
        self,
        session: AsyncSession,
    ) -> None:
        super().__init__(session)

    # ==============================================================
    # GET BY ID
    # ==============================================================

    async def get_by_id(
        self,
        expense_id: str,
    ) -> ExpenseModel | None:
        """
        Retrieve an expense by its unique ID.
        """

        result = await self.session.execute(
            select(ExpenseModel)
            .options(selectinload(ExpenseModel.claim))
            .where(
                ExpenseModel.id == expense_id,
            )
        )

        return result.scalar_one_or_none()

    # ==============================================================
    # GET BY ID + CLAIM
    # ==============================================================

    async def get_by_id_and_claim_id(
        self,
        expense_id: str,
        claim_id: str,
    ) -> ExpenseModel | None:
        """
        Retrieve an expense belonging to a specific claim.

        This prevents accidentally operating on an expense that
        belongs to another claim.
        """

        result = await self.session.execute(
            select(ExpenseModel)
            .where(
                ExpenseModel.id == expense_id,
                ExpenseModel.claim_id == claim_id,
            )
        )

        return result.scalar_one_or_none()

    # ==============================================================
    # GET BY CLAIM
    # ==============================================================

    async def get_by_claim_id(
        self,
        claim_id: str,
        *,
        offset: int = 0,
        limit: int = 100,
    ) -> list[ExpenseModel]:
        """
        Retrieve all expenses belonging to a claim.
        """

        result = await self.session.execute(
            select(ExpenseModel)
            .where(
                ExpenseModel.claim_id == claim_id,
            )
            .order_by(
                ExpenseModel.date.desc(),
                ExpenseModel.id,
            )
            .offset(offset)
            .limit(limit),
        )

        return list(
            result.scalars().all()
        )

    # ==============================================================
    # COUNT BY CLAIM
    # ==============================================================

    async def count_by_claim_id(
        self,
        claim_id: str,
    ) -> int:
        """
        Return the number of expenses belonging to a claim.
        """

        from sqlalchemy import func

        result = await self.session.execute(
            select(
                func.count(ExpenseModel.id)
            )
            .where(
                ExpenseModel.claim_id == claim_id,
            )
        )

        return result.scalar_one()

    # ==============================================================
    # CREATE
    # ==============================================================

    async def create(
        self,
        expense: ExpenseModel,
    ) -> ExpenseModel:
        """
        Persist a new expense.
        """

        self.session.add(expense)

        await self.session.flush()

        return expense

    # ==============================================================
    # UPDATE
    # ==============================================================

    async def update(
        self,
        expense: ExpenseModel,
    ) -> ExpenseModel:
        """
        Flush changes made to an existing expense.
        """

        await self.session.flush()

        return expense

    # ==============================================================
    # DELETE
    # ==============================================================

    async def delete(
        self,
        expense: ExpenseModel,
    ) -> None:
        """
        Delete an expense.
        """

        await self.session.delete(expense)

        await self.session.flush()