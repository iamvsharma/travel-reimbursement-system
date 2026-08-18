from __future__ import annotations

import asyncio
import logging

from aiokafka import AIOKafkaConsumer
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
)

from app.config import WorkerSettings
from app.handler import ReceiptEventHandler


logger = logging.getLogger(
    "receipt-events-worker",
)


class ReceiptEventConsumer:

    def __init__(self, *, settings: WorkerSettings, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._settings = settings
        self._consumer = AIOKafkaConsumer(
            settings.kafka_topic,
            bootstrap_servers=settings.kafka_bootstrap_servers,
            group_id=settings.kafka_group_id,
            client_id=settings.kafka_client_id,
            auto_offset_reset=settings.kafka_auto_offset_reset,
            enable_auto_commit=False,
            session_timeout_ms=settings.kafka_session_timeout_ms,
            heartbeat_interval_ms=settings.kafka_heartbeat_interval_ms,
            max_poll_interval_ms=settings.kafka_max_poll_interval_ms,
            value_deserializer=lambda value: value,
        )

        self._handler = ReceiptEventHandler(session_factory)
        self._stopping = asyncio.Event()

    async def start(self) -> None:

        logger.info(
            "Starting receipt event consumer",
            extra={
                "topic": self._settings.kafka_topic,
                "group_id": self._settings.kafka_group_id,
                "bootstrap_servers": (
                    self._settings
                    .kafka_bootstrap_servers
                ),
            },
        )

        await self._consumer.start()

        try:
            await self._consume()
        finally:
            await self._consumer.stop()
            logger.info("Receipt event consumer stopped")

    async def _consume(self) -> None:
        try:

            async for message in self._consumer:

                if self._stopping.is_set():
                    break

                await self._process_message(
                    message,
                )

        except asyncio.CancelledError:

            logger.info(
                "Consumer cancellation received",
            )

            raise

    async def _process_message(
        self,
        message,
    ) -> None:

        logger.info(
            "Kafka message received",
            extra={
                "topic": message.topic,
                "partition": message.partition,
                "offset": message.offset,
            },
        )

        try:

            await self._handler.handle(
                message.value,
            )

            # ----------------------------------------------------------
            # CRITICAL:
            # Commit Kafka only AFTER PostgreSQL succeeds.
            # ----------------------------------------------------------

            await self._consumer.commit()

            logger.info(
                "Kafka message committed",
                extra={
                    "topic": message.topic,
                    "partition": message.partition,
                    "offset": message.offset,
                },
            )

        except Exception:

            logger.exception(
                "Failed to process Kafka message",
                extra={
                    "topic": message.topic,
                    "partition": message.partition,
                    "offset": message.offset,
                },
            )

            # Do NOT commit.
            #
            # The message remains uncommitted.
            #
            # In a production system we will eventually add
            # retry/DLQ handling here.
            raise

    async def stop(self) -> None:

        self._stopping.set()