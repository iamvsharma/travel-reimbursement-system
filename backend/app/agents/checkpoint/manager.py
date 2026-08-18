from __future__ import annotations
from contextlib import AsyncExitStack
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver


class CheckpointManager:
    """
    Manages the lifecycle of the LangGraph checkpointer.

    The application owns this object for its entire process
    lifetime.
    """

    def __init__(self, database_url: str) -> None:
        self.database_url = database_url
        self._stack = AsyncExitStack()
        self.checkpointer: AsyncPostgresSaver | None = None

    async def start(self) -> None:
        self.checkpointer = await self._stack.enter_async_context(AsyncPostgresSaver.from_conn_string(self.database_url))
        await self.checkpointer.setup()

    async def close(self) -> None:
        await self._stack.aclose()
        self.checkpointer = None