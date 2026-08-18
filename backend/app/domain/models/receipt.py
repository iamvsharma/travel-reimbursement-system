from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any, TYPE_CHECKING

from sqlalchemy import (
    DateTime,
    ForeignKey,
    JSON,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.domain.models.base import Base


if TYPE_CHECKING:
    from app.domain.models.expense import ExpenseModel


class ReceiptModel(Base):
    """
    Database model representing a receipt uploaded
    for an expense.

    The actual file is stored in MinIO/S3.

    PostgreSQL stores:
        - file metadata
        - object-storage location
        - upload lifecycle
        - OCR information
        - validation information
        - processing information
    """

    __tablename__ = "receipts"

    # ==============================================================
    # IDENTITY
    # ==============================================================

    id: Mapped[str] = mapped_column(
        String(50),
        primary_key=True,
    )

    # ==============================================================
    # EXPENSE
    # ==============================================================

    expense_id: Mapped[str] = mapped_column(
        ForeignKey(
            "expenses.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    # ==============================================================
    # FILE METADATA
    # ==============================================================

    file_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    content_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    file_size: Mapped[int] = mapped_column(
        nullable=False,
    )

    # ==============================================================
    # OBJECT STORAGE
    # ==============================================================

    bucket_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    object_key: Mapped[str] = mapped_column(
        String(1024),
        nullable=False,
        unique=True,
        index=True,
    )

    # ==============================================================
    # UPLOAD LIFECYCLE
    # ==============================================================

    upload_status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="UPLOAD_PENDING",
        server_default="UPLOAD_PENDING",
        index=True,
    )

    upload_error: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    uploaded_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # ==============================================================
    # MULTIPART UPLOAD
    # ==============================================================

    multipart_upload_id: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    # ==============================================================
    # OCR
    # ==============================================================

    text_extracted: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    confidence_score: Mapped[Decimal | None] = mapped_column(
        Numeric(5, 4),
        nullable=True,
    )

    ocr_meta: Mapped[dict[str, Any] | None] = mapped_column(
        JSON,
        nullable=True,
    )

    # ==============================================================
    # PROCESSING
    # ==============================================================

    processing_status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="PENDING",
        server_default="PENDING",
        index=True,
    )

    processing_error: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    processed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # ==============================================================
    # VALIDATION
    # ==============================================================

    validation_status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="PENDING",
        server_default="PENDING",
        index=True,
    )

    validation_error: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    validated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # ==============================================================
    # TIMESTAMPS
    # ==============================================================

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    # ==============================================================
    # RELATIONSHIP
    # ==============================================================

    expense: Mapped["ExpenseModel"] = relationship(
        "ExpenseModel",
        back_populates="receipts",
    )