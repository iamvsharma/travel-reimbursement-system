from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class WorkerSettings(BaseSettings):
    """
    Configuration for the receipt event worker.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ------------------------------------------------------------------
    # Application
    # ------------------------------------------------------------------

    app_name: str = "receipt-events-worker"
    environment: str = "development"

    # ------------------------------------------------------------------
    # Kafka
    # ------------------------------------------------------------------

    kafka_bootstrap_servers: str = Field(
        default="kafka:9092",
    )

    kafka_topic: str = Field(
        default="receipt.events",
    )

    kafka_group_id: str = Field(
        default="receipt-events-worker",
    )

    kafka_client_id: str = Field(
        default="receipt-events-worker",
    )

    kafka_auto_offset_reset: str = Field(
        default="earliest",
    )

    kafka_enable_auto_commit: bool = Field(
        default=False,
    )

    kafka_session_timeout_ms: int = Field(
        default=30_000,
    )

    kafka_heartbeat_interval_ms: int = Field(
        default=10_000,
    )

    kafka_max_poll_interval_ms: int = Field(
        default=300_000,
    )

    # ------------------------------------------------------------------
    # Database
    # ------------------------------------------------------------------

    database_url: str = Field(
        ...,
        description="SQLAlchemy async database URL.",
    )

    # ------------------------------------------------------------------
    # MinIO
    # ------------------------------------------------------------------

    minio_bucket: str = Field(
        default="travel-receipts",
    )

    # ------------------------------------------------------------------
    # Processing
    # ------------------------------------------------------------------

    max_retries: int = Field(
        default=3,
        ge=0,
    )

    retry_delay_seconds: float = Field(
        default=2.0,
        gt=0,
    )


@lru_cache
def get_settings() -> WorkerSettings:
    return WorkerSettings()