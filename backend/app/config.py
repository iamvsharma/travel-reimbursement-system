from typing import Optional
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # Application
    APP_NAME: str = "travel-reimbursement-system"
    APP_ENV: str = "development"
    DEBUG: bool = True
    LOG_LEVEL: str = "INFO"
    PORT: int = 8000
    HOST: str = "0.0.0.0"

    # Database
    DB_HOST: str = "localhost"
    DB_PORT: int = 5432
    DB_USER: str = "postgres"
    DB_PASSWORD: str = "postgres"
    DB_NAME: str = "travel_reimbursement"
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/travel_reimbursement"
    LANGGRAPH_DATABASE_URL:str = "postgresql://postgres:postgres@localhost:5432/travel_reimbursement"

    # Cache
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_URL: str = "redis://localhost:6379/0"
    EMPLOYEE_CACHE_TTL: int = 300

    # Storage
    STORAGE_PROVIDER: str = "local"
    STORAGE_ENDPOINT: Optional[str] = "http://localhost:9000"
    STORAGE_ACCESS_KEY: Optional[str] = "minioadmin"
    STORAGE_SECRET_KEY: Optional[str] = "minioadmin"
    STORAGE_BUCKET_NAME: str = "travel-receipts"
    STORAGE_REGION: str = "us-east-1"
    MINIO_ENDPOINT: str = "localhost:9000"
    presigned_url_expiry: int = 900

    MINIO_ACCESS_KEY: str = "minioadmin"

    MINIO_SECRET_KEY: str = "minioadmin"

    MINIO_BUCKET: str = "travel-reimbursement"

    MINIO_SECURE: bool = False

    # LLM Gateway Settings
    LLM_PROVIDER: str = "mock"  # openai | bedrock | mock
    LLM_MODEL: str = "gpt-4o"
    OPENAI_API_KEY: Optional[str] = None

    # AWS
    AWS_ACCESS_KEY_ID: Optional[str] = None
    AWS_SECRET_ACCESS_KEY: Optional[str] = None
    AWS_REGION: str = "us-east-1"

    # Messaging
    QUEUE_PROVIDER: str = "local"
    SQS_QUEUE_URL: Optional[str] = None

    # Security
    JWT_SECRET: str = "supersecretjwtkeyforlocaldevelopmentonly12345!"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60


settings = Settings()
