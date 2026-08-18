from __future__ import annotations

import asyncio
import logging
import signal

from app.config import get_settings
from app.consumer import ReceiptEventConsumer
from app.database import create_session_factory


logger = logging.getLogger(
    "receipt-events-worker",
)


async def main() -> None:
    settings = get_settings()
    logging.basicConfig(
        level=logging.INFO,
        format=(
            "%(asctime)s "
            "%(levelname)s "
            "%(name)s "
            "%(message)s"
        ),
    )

    session_factory = create_session_factory(
        settings,
    )

    consumer = ReceiptEventConsumer(
        settings=settings,
        session_factory=session_factory,
    )

    loop = asyncio.get_running_loop()
    stop_event = asyncio.Event()

    def request_shutdown() -> None:

        logger.info(
            "Shutdown signal received",
        )

        stop_event.set()

    for sig in (
        signal.SIGTERM,
        signal.SIGINT,
    ):
        try:
            loop.add_signal_handler(
                sig,
                request_shutdown,
            )
        except NotImplementedError:
            # Windows does not support all asyncio
            # signal handlers.
            pass

    consumer_task = asyncio.create_task(
        consumer.start(),
    )

    try:

        await stop_event.wait()

    finally:

        await consumer.stop()

        consumer_task.cancel()

        try:
            await consumer_task
        except asyncio.CancelledError:
            pass


if __name__ == "__main__":
    asyncio.run(main())