from __future__ import annotations
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

class CheckpointManager:
    """
    Owns the lifecycle of the LangGraph PostgreSQL checkpointer.
    """

    def __init__(self, database_url: str) -> None:
        self.database_url = database_url
        self.checkpointer: AsyncPostgresSaver | None = None

    async def start(self) -> None:
        self.checkpointer = AsyncPostgresSaver.from_conn_string(self.database_url)
        await self.checkpointer.setup()

    async def close(self) -> None:
        if self.checkpointer is not None:
            await self.checkpointer.close()
            self.checkpointer = None