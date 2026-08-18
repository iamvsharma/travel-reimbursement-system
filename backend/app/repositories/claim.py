from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.domain.models.claim import ClaimModel
from app.domain.models.expense import ExpenseModel
from app.domain.schemas.enums import ClaimStatus
from app.repositories.base import BaseRepository


class ClaimRepository(BaseRepository[ClaimModel]):
    """
    Repository for Claim persistence operations.
    """

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session=session)

    async def get_by_id(self,claim_id: str) -> ClaimModel | None:
        """
        Retrieve a claim by ID including its expenses.
        """

        result = await self.session.execute(
            select(ClaimModel)
            .options(
                selectinload(ClaimModel.expenses),
                selectinload(ClaimModel.decision),
                selectinload(ClaimModel.human_reviews),
                )
            .where(ClaimModel.id == claim_id)
        )

        return result.scalar_one_or_none()
    
    
    async def get_all(
        self,
        *,
        offset: int = 0,
        limit: int = 100,
    ) -> list[ClaimModel]:
        """
        Retrieve claims using offset-based pagination.
        """

        result = await self.session.execute(
            select(ClaimModel)
            .options(
                selectinload(ClaimModel.expenses),
            )
            .order_by(
                ClaimModel.created_at.desc(),
            )
            .offset(offset)
            .limit(limit),
        )

        return list(
            result.scalars().unique().all()
        )
        
        
    async def create(self,claim: ClaimModel,) -> ClaimModel:
        """
        Persist a new claim.
        """
        self.session.add(claim)
        await self.session.flush()
        return claim

    async def update(self,claim: ClaimModel) -> ClaimModel:
        """
        Flush changes to an existing claim.
        """
        await self.session.flush()
        return claim

    async def delete(self,claim: ClaimModel,) -> None:
        """
        Delete a claim.
        """
        await self.session.delete(claim)
        await self.session.flush()
        
    # ==============================================================
    # GET BY EMPLOYEE
    # ==============================================================

    async def get_by_employee_id(self,employee_id: str,*,offset: int = 0,limit: int = 100) -> list[ClaimModel]:
        """
        Retrieve claims belonging to an employee.
        """

        result = await self.session.execute(
            select(ClaimModel)
            .options( selectinload(ClaimModel.expenses) )
            .where( ClaimModel.employee_id == employee_id )
            .order_by( ClaimModel.created_at.desc() )
            .offset(offset)
            .limit(limit),
        )

        return list(
            result.scalars().unique().all()
        )
        
    # ==============================================================
    # GET BY STATUS
    # ==============================================================

    async def get_by_status(self,status: str, *,offset: int = 0,limit: int = 100,) -> list[ClaimModel]:
        """
        Retrieve claims by lifecycle status.
        """

        result = await self.session.execute(
            select(ClaimModel)
            .options(selectinload(ClaimModel.expenses),)
            .where(ClaimModel.status == status,)
            .order_by(ClaimModel.created_at.desc())
            .offset(offset)
            .limit(limit),
        )

        return list(result.scalars().unique().all())