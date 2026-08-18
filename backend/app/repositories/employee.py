from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.models.employee import EmployeeModel
from app.domain.schemas.employee import Employee
from app.repositories.base import BaseRepository


class EmployeeRepository(BaseRepository[EmployeeModel]):
    """
    Repository responsible for Employee persistence operations.

    Transaction ownership remains outside the repository. The repository
    performs database operations but does not commit transactions.
    """

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(session)

    async def get_by_id(
        self,
        employee_id: str,
    ) -> EmployeeModel | None:
        """
        Retrieve an employee by primary key.

        Uses AsyncSession.get(), which is preferable for direct
        primary-key lookups and can take advantage of SQLAlchemy's
        identity map.
        """

        result = await self.session.execute(
        select(EmployeeModel)
        .options(
            selectinload(EmployeeModel.claims)
        )
        .where(
            EmployeeModel.id == employee_id
        ))

        return result.scalar_one_or_none()

    async def create(
        self,
        employee: Employee,
    ) -> EmployeeModel:
        """
        Add a new employee to the current transaction.

        The entity is flushed so database-generated values and
        constraints can be detected before returning.

        Commit is intentionally not performed here. Transaction
        ownership belongs to the service/application layer.
        """

        db_employee = EmployeeModel(
            id=employee.id,
            name=employee.name,
            grade=employee.grade.value,
            department=employee.department,
        )

        self.session.add(db_employee)

        await self.session.flush()

        return db_employee

    async def list_all(
        self,
        *,
        offset: int = 0,
        limit: int = 100,
    ) -> Sequence[EmployeeModel]:
        """
        Retrieve employees using pagination.

        Args:
            offset: Number of rows to skip.
            limit: Maximum number of rows to return.
        """

        statement = (
            select(EmployeeModel)
            .options(selectinload(EmployeeModel.claims))
            .order_by(EmployeeModel.id)
            .offset(offset)
            .limit(limit)
        )

        result = await self.session.execute(statement)

        return result.scalars().all()

    async def exists(
        self,
        employee_id: str,
    ) -> bool:
        """
        Check whether an employee exists.

        Uses a lightweight existence query rather than loading
        the complete EmployeeModel.
        """

        statement = (
            select(EmployeeModel.id)
            .where(EmployeeModel.id == employee_id)
        )

        result = await self.session.scalar(statement)

        return result is not None