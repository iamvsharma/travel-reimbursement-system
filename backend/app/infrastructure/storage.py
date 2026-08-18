from typing import Any

import aioboto3
from botocore.config import Config

from app.config import settings


class MinIOClient:
    """
    Application-level asynchronous MinIO/S3 client manager.
    """

    def __init__(self) -> None:
        self.session = aioboto3.Session()
        self.client: Any | None = None
        self._context: Any | None = None

    async def connect(self) -> None:
        """
        Create and initialize the MinIO S3 client.
        """

        self._context = self.session.client(
            "s3",
            endpoint_url=settings.STORAGE_ENDPOINT,
            aws_access_key_id=settings.STORAGE_ACCESS_KEY,
            aws_secret_access_key=settings.STORAGE_SECRET_KEY,
            region_name=settings.STORAGE_REGION,
            config=Config(
                connect_timeout=5,
                read_timeout=5,
                retries={
                    "max_attempts": 3,
                    "mode": "standard",
                },
            ),
        )

        self.client = await self._context.__aenter__()

    async def check_health(self) -> bool:
        """
        Check whether MinIO is reachable.
        """

        if self.client is None:
            return False

        try:
            await self.client.list_buckets()
            return True

        except Exception:
            return False

    async def close(self) -> None:
        """
        Close the MinIO client.
        """

        if self._context is not None:
            await self._context.__aexit__(
                None,
                None,
                None,
            )

        self.client = None
        self._context = None


minio_client = MinIOClient()