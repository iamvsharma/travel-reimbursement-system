from __future__ import annotations

import logging

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.event_parser import parse_receipt_event
from app.repositories.receipt import ReceiptRepository


logger = logging.getLogger(
    "receipt-events-worker",
)


class ReceiptEventHandler:

    def __init__(self,session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    async def handle(self, payload: bytes) -> None:

        event = parse_receipt_event(payload)

        logger.info(
            "Processing receipt upload event",
            extra={
                "bucket_name": event.bucket_name,
                "object_key": event.object_key,
                "event_name": event.event_name,
                "etag": event.etag,
            },
        )

        async with self._session_factory() as session:
            try:
                repository = ReceiptRepository(session)

                updated = await repository.mark_uploaded(event)

                if not updated:
                    raise RuntimeError(
                        f"Receipt not found for "
                        f"object_key={event.object_key}"
                    )

                await session.commit()

            except Exception:
                await session.rollback()
                raise

        logger.info(
            "Receipt upload event processed",
            extra={
                "object_key": event.object_key,
            },
        )