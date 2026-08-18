from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.receipt import ReceiptModel
from enum import StrEnum


from ..event_parser import ReceiptUploadedEvent

class ReceiptUploadStatus(StrEnum):
    UPLOAD_PENDING = "UPLOAD_PENDING"
    UPLOADING = "UPLOADING"
    UPLOAD_COMPLETE = "UPLOAD_COMPLETE"
    UPLOAD_FAILED = "UPLOAD_FAILED"


class ReceiptRepository:

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def mark_uploaded(self,event: ReceiptUploadedEvent) -> bool:
        """
        Mark the receipt as uploaded.

        Returns:
            True  -> receipt was updated
            False -> receipt was not found
        """

        result = await self._session.execute(
            select(ReceiptModel)
            .where(
                ReceiptModel.object_key
                == event.object_key
            )
            .with_for_update()
        )

        receipt = result.scalar_one_or_none()

        if receipt is None:
            return False

        # --------------------------------------------------------------
        # Idempotency
        # --------------------------------------------------------------

        if receipt.upload_status == ReceiptUploadStatus.UPLOAD_COMPLETE:
            return True

        # --------------------------------------------------------------
        # Update
        # --------------------------------------------------------------

        receipt.upload_status = ReceiptUploadStatus.UPLOAD_COMPLETE
        receipt.upload_error = None
        receipt.uploaded_at = datetime.now(
            timezone.utc,
        )

        # Keep DB timestamp updated if your model does not do it
        # automatically.
        receipt.updated_at = datetime.now(
            timezone.utc,
        )

        return True