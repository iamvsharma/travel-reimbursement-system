from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.models.receipt import ReceiptModel


class ReceiptRepository:
    """
    Repository responsible for Receipt persistence and queries.

    This class must not contain:
        - file upload logic
        - MinIO/S3 logic
        - OCR logic
        - validation/business rules
        - claim/expense workflow decisions

    Those responsibilities belong to the appropriate service layer.
    """

    def __init__(
        self,
        session: AsyncSession,
    ) -> None:
        self._session = session

    # ==============================================================
    # CREATE
    # ==============================================================

    async def create(
        self,
        receipt: ReceiptModel,
    ) -> ReceiptModel:
        """
        Persist a new receipt.
        """

        self._session.add(receipt)

        await self._session.flush()

        return receipt

    # ==============================================================
    # GET BY ID
    # ==============================================================

    async def get_by_id(
        self,
        receipt_id: str,
    ) -> ReceiptModel | None:
        """
        Retrieve a receipt by its unique identifier.
        """

        result = await self._session.execute(
            select(ReceiptModel)
            .where(
                ReceiptModel.id == receipt_id,
            )
        )

        return result.scalar_one_or_none()

    # ==============================================================
    # GET BY ID + EXPENSE
    # ==============================================================

    async def get_by_id_and_expense_id(
        self,
        receipt_id: str,
        expense_id: str,
    ) -> ReceiptModel | None:
        """
        Retrieve a receipt belonging to a specific expense.

        This protects the Expense -> Receipt aggregate boundary.
        """

        result = await self._session.execute(
            select(ReceiptModel)
            .where(
                ReceiptModel.id == receipt_id,
                ReceiptModel.expense_id == expense_id,
            )
        )

        return result.scalar_one_or_none()

    # ==============================================================
    # GET BY EXPENSE
    # ==============================================================

    async def get_by_expense_id(
        self,
        expense_id: str,
        *,
        offset: int = 0,
        limit: int = 100,
    ) -> list[ReceiptModel]:
        """
        Retrieve receipts belonging to an expense.
        """

        result = await self._session.execute(
            select(ReceiptModel)
            .where(
                ReceiptModel.expense_id == expense_id,
            )
            .order_by(
                ReceiptModel.uploaded_at.desc(),
                ReceiptModel.id,
            )
            .offset(offset)
            .limit(limit)
        )

        return list(result.scalars().all())

    # ==============================================================
    # COUNT BY EXPENSE
    # ==============================================================

    async def count_by_expense_id(
        self,
        expense_id: str,
    ) -> int:
        """
        Return the number of receipts attached to an expense.
        """

        from sqlalchemy import func

        result = await self._session.execute(
            select(
                func.count(ReceiptModel.id)
            )
            .where(
                ReceiptModel.expense_id == expense_id,
            )
        )

        return result.scalar_one()

    # ==============================================================
    # UPDATE
    # ==============================================================

    async def update(
        self,
        receipt: ReceiptModel,
    ) -> ReceiptModel:
        """
        Flush changes made to an existing receipt.
        """

        await self._session.flush()

        return receipt

    # ==============================================================
    # DELETE
    # ==============================================================

    async def delete(
        self,
        receipt: ReceiptModel,
    ) -> None:
        """
        Delete a receipt record.
        """

        await self._session.delete(receipt)

        await self._session.flush()