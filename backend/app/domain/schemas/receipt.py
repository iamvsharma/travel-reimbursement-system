from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import Field, field_validator

from app.domain.schemas.base import DomainSchema
from app.domain.schemas.enums import (
    ReceiptProcessingStatus,
    ReceiptUploadStatus,
    ReceiptValidationStatus,
)


# ============================================================================
# COMMON
# ============================================================================


class ReceiptBase(DomainSchema):
    """
    Common receipt metadata supplied by the client.
    """

    file_name: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="Original uploaded file name.",
    )

    content_type: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="MIME type of the uploaded file.",
    )

    file_size: int = Field(
        ...,
        gt=0,
        description="File size in bytes.",
    )

    # ------------------------------------------------------------------------
    # Validators
    # ------------------------------------------------------------------------

    @field_validator("file_name")
    @classmethod
    def validate_file_name(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError(
                "File name cannot be empty."
            )

        return value

    @field_validator("content_type")
    @classmethod
    def validate_content_type(cls, value: str) -> str:
        value = value.strip().lower()

        if not value:
            raise ValueError(
                "Content type cannot be empty."
            )

        return value


# ============================================================================
# CREATE
# ============================================================================


class ReceiptCreate(ReceiptBase):
    """
    Create a receipt upload session.

    Receipt ID and object-storage information are generated
    by the backend.
    """

    pass


# ============================================================================
# SINGLE-PART UPLOAD
# ============================================================================


class ReceiptUploadResponse(DomainSchema):
    """
    Response returned for a direct-to-MinIO receipt upload.

    The client POSTs multipart form data to ``url``:

    1. Add every key/value from ``fields`` as form fields.
    2. Add the file last under ``file_field``.
    3. Call ``POST /receipts/{receipt_id}/upload-complete`` afterward.
    """

    receipt_id: str = Field(
        ...,
        min_length=1,
        max_length=50,
        description="Receipt identifier.",
    )

    object_key: str = Field(
        ...,
        min_length=1,
        max_length=1024,
        description="Object-storage object key.",
    )

    bucket_name: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="Object-storage bucket name.",
    )

    method: str = Field(
        default="POST",
        description="HTTP method the client must use against MinIO.",
    )

    url: str = Field(
        ...,
        min_length=1,
        max_length=4096,
        description="MinIO POST endpoint for the upload.",
    )

    fields: dict[str, str] = Field(
        ...,
        description="Hidden form fields required by the presigned POST policy.",
    )

    file_field: str = Field(
        default="file",
        description="Form field name for the file. It must be sent last.",
    )

    content_type: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="MIME type declared for the uploaded file.",
    )

    expires_in: int = Field(
        ...,
        gt=0,
        description="Number of seconds until the upload policy expires.",
    )


# ============================================================================
# MULTIPART UPLOAD
# ============================================================================


class MultipartUploadResponse(DomainSchema):
    """
    Response returned after initiating a multipart upload.
    """

    receipt_id: str = Field(
        ...,
        min_length=1,
        max_length=50,
        description="Receipt identifier.",
    )

    upload_id: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="Object-storage multipart upload ID.",
    )

    object_key: str = Field(
        ...,
        min_length=1,
        max_length=1024,
        description="Object-storage object key.",
    )

    bucket_name: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="Object-storage bucket name.",
    )


class MultipartPartUploadResponse(DomainSchema):
    """
    Response containing a presigned URL for uploading
    one multipart object part.
    """

    receipt_id: str = Field(
        ...,
        min_length=1,
        max_length=50,
        description="Receipt identifier.",
    )

    upload_id: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="Object-storage multipart upload ID.",
    )

    part_number: int = Field(
        ...,
        ge=1,
        le=10_000,
        description="Multipart part number.",
    )

    url: str = Field(
        ...,
        min_length=1,
        max_length=4096,
        description="Presigned URL for uploading the part.",
    )

    expires_in: int = Field(
        ...,
        gt=0,
        description="Number of seconds until the URL expires.",
    )


class MultipartPartRequest(DomainSchema):
    """
    A completed multipart upload part.

    The ETag is returned by object storage after the
    client successfully uploads the part.
    """

    part_number: int = Field(
        ...,
        ge=1,
        le=10_000,
        description="Multipart part number.",
    )

    etag: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="ETag returned by object storage.",
    )

    @field_validator("etag")
    @classmethod
    def validate_etag(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError(
                "ETag cannot be empty."
            )

        return value


class MultipartCompleteRequest(DomainSchema):
    """
    Request used to complete a multipart upload.
    """

    upload_id: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="Object-storage multipart upload ID.",
    )

    parts: list[MultipartPartRequest] = Field(
        ...,
        min_length=1,
        description="Completed multipart upload parts.",
    )

    @field_validator("upload_id")
    @classmethod
    def validate_upload_id(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError(
                "Upload ID cannot be empty."
            )

        return value

    @field_validator("parts")
    @classmethod
    def validate_parts(
        cls,
        value: list[MultipartPartRequest],
    ) -> list[MultipartPartRequest]:

        part_numbers = [
            part.part_number
            for part in value
        ]

        if len(part_numbers) != len(set(part_numbers)):
            raise ValueError(
                "Multipart part numbers must be unique."
            )

        return sorted(
            value,
            key=lambda part: part.part_number,
        )


class MultipartCompleteResponse(DomainSchema):
    """
    Response returned after successfully completing
    a multipart upload.
    """

    receipt_id: str = Field(
        ...,
        min_length=1,
        max_length=50,
        description="Receipt identifier.",
    )

    upload_id: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="Completed multipart upload ID.",
    )

    object_key: str = Field(
        ...,
        min_length=1,
        max_length=1024,
        description="Object-storage object key.",
    )

    etag: str | None = Field(
        default=None,
        description="Final object ETag.",
    )


class MultipartAbortRequest(DomainSchema):
    """
    Request used to abort an incomplete multipart upload.
    """

    upload_id: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="Object-storage multipart upload ID.",
    )

    @field_validator("upload_id")
    @classmethod
    def validate_upload_id(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError(
                "Upload ID cannot be empty."
            )

        return value


class MultipartAbortResponse(DomainSchema):
    """
    Response returned after aborting a multipart upload.
    """

    receipt_id: str = Field(
        ...,
        min_length=1,
        max_length=50,
        description="Receipt identifier.",
    )

    upload_id: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="Aborted multipart upload ID.",
    )

    message: str = Field(
        default="Multipart upload aborted successfully.",
        description="Operation result.",
    )


# ============================================================================
# RECEIPT RESPONSE
# ============================================================================


class Receipt(DomainSchema):
    """
    Persisted receipt representation.

    PostgreSQL stores the receipt metadata.
    The actual file is stored in MinIO/S3.
    """

    # =========================================================================
    # IDENTITY
    # =========================================================================

    id: str = Field(
        ...,
        min_length=1,
        max_length=50,
    )

    expense_id: str = Field(
        ...,
        min_length=1,
        max_length=50,
    )

    # =========================================================================
    # FILE METADATA
    # =========================================================================

    file_name: str = Field(
        ...,
        min_length=1,
        max_length=255,
    )

    content_type: str = Field(
        ...,
        min_length=1,
        max_length=100,
    )

    file_size: int = Field(
        ...,
        gt=0,
    )

    # =========================================================================
    # OBJECT STORAGE
    # =========================================================================

    bucket_name: str = Field(
        ...,
        min_length=1,
        max_length=255,
    )

    object_key: str = Field(
        ...,
        min_length=1,
        max_length=1024,
    )

    # =========================================================================
    # UPLOAD LIFECYCLE
    # =========================================================================

    upload_status: ReceiptUploadStatus

    upload_error: str | None = None

    uploaded_at: datetime | None = None

    multipart_upload_id: str | None = None

    # =========================================================================
    # OCR
    # =========================================================================

    text_extracted: str | None = None

    confidence_score: Decimal | None = Field(
        default=None,
        ge=Decimal("0.0000"),
        le=Decimal("1.0000"),
        max_digits=5,
        decimal_places=4,
        description="OCR confidence score between 0 and 1.",
    )

    ocr_meta: dict[str, Any] | None = None

    # =========================================================================
    # PROCESSING
    # =========================================================================

    processing_status: ReceiptProcessingStatus

    processing_error: str | None = None

    processed_at: datetime | None = None

    # =========================================================================
    # VALIDATION
    # =========================================================================

    validation_status: ReceiptValidationStatus

    validation_error: str | None = None

    validated_at: datetime | None = None

    # =========================================================================
    # TIMESTAMPS
    # =========================================================================

    created_at: datetime

    updated_at: datetime