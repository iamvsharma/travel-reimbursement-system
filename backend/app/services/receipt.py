from __future__ import annotations

from datetime import datetime, timezone
from typing import Sequence

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import (
    ResourceNotFoundError,
    ValidationError,
)
from app.core.ids import generate_receipt_id
from app.domain.schemas.enums import ReceiptUploadStatus

from app.domain.models.receipt import (
    ReceiptModel,
)

from app.domain.schemas.receipt import (
    Receipt,
    ReceiptCreate,
    ReceiptUploadResponse,
)

from app.repositories.expense import ExpenseRepository
from app.repositories.receipt import ReceiptRepository

from app.services.storage import (
    CompletedPart,
    MultipartUpload,
    ObjectStorageService,
    PresignedPart,
    PresignedUpload,
)


class ReceiptService:
    """
    Production-grade receipt management service.

    Responsibilities
    ----------------

    - Validate expense ownership.
    - Validate claim lifecycle.
    - Validate receipt metadata.
    - Create receipt records.
    - Generate storage keys.
    - Generate presigned upload URLs.
    - Manage multipart uploads.
    - Complete multipart uploads.
    - Abort failed uploads.
    - Generate secure download URLs.
    - Delete receipts.

    File bytes are NEVER uploaded through FastAPI.

    The browser/client uploads directly to object storage
    using presigned URLs.
    """

    # ==============================================================
    # CONFIGURATION
    # ==============================================================

    DEFAULT_URL_EXPIRATION = 900  # 15 minutes
    MAX_URL_EXPIRATION = 3600
    MIN_PART_SIZE = 5 * 1024 * 1024       # 5 MiB
    DEFAULT_PART_SIZE = 10 * 1024 * 1024  # 10 MiB
    MAX_PARTS = 10_000

    # Supported receipt types.

    ALLOWED_CONTENT_TYPES: frozenset[str] = frozenset(
        {
            "application/pdf",
            "image/jpeg",
            "image/png",
            "image/webp",
        }
    )

    # ==============================================================
    # INITIALIZATION
    # ==============================================================

    def __init__(
        self,
        session: AsyncSession,
        repository: ReceiptRepository,
        expense_repository: ExpenseRepository,
        storage: ObjectStorageService,
        upload_url_expiry: int = DEFAULT_URL_EXPIRATION,
    ) -> None:

        self._session = session
        self._repository = repository
        self._expense_repository = expense_repository
        self._storage = storage

        self._validate_expiration(upload_url_expiry)
        self._upload_url_expiry = upload_url_expiry

    # ==============================================================
    # VALIDATE EXPENSE
    # ==============================================================

    async def _get_expense(
        self,
        expense_id: str,
    ):
        """
        Retrieve the parent expense.

        A receipt cannot exist without an expense.
        """

        expense_id = expense_id.strip()

        if not expense_id:
            raise ValidationError(
                "Expense ID is required."
            )

        expense = await self._expense_repository.get_by_id(
            expense_id,
        )

        if expense is None:
            raise ResourceNotFoundError(
                resource="Expense",
                identifier=expense_id,
            )

        return expense

    # ==============================================================
    # CLAIM VALIDATION
    # ==============================================================

    @staticmethod
    def _validate_claim_is_editable(
        expense,
    ) -> None:
        """
        Receipts can only be uploaded while the claim is editable.

        Expected relationship:

            ExpenseModel
                ↓
            ClaimModel

        Claim status must be DRAFT.
        """

        claim = getattr(
            expense,
            "claim",
            None,
        )

        if claim is None:
            raise ValidationError(
                "Unable to determine the parent claim."
            )

        status = (
            claim.status.value
            if hasattr(claim.status, "value")
            else claim.status
        )

        if status != "DRAFT":
            raise ValidationError(
                "Receipts can only be added to draft claims.",
                details={
                    "claim_id": claim.id,
                    "status": status,
                },
            )

    # ==============================================================
    # FILE VALIDATION
    # ==============================================================

    @classmethod
    def _validate_file_metadata(
        cls,
        *,
        file_name: str,
        content_type: str,
        file_size: int,
    ) -> tuple[str, str]:
        """
        Validate receipt metadata before generating
        upload URLs.
        """

        file_name = file_name.strip()
        content_type = content_type.strip().lower()

        if not file_name:
            raise ValidationError(
                "Receipt file name is required."
            )

        if len(file_name) > 255:
            raise ValidationError(
                "Receipt file name cannot exceed 255 characters."
            )

        if not content_type:
            raise ValidationError(
                "Receipt content type is required."
            )

        if content_type not in cls.ALLOWED_CONTENT_TYPES:
            raise ValidationError(
                "Unsupported receipt content type.",
                details={
                    "content_type": content_type,
                    "allowed": sorted(
                        cls.ALLOWED_CONTENT_TYPES
                    ),
                },
            )

        if file_size <= 0:
            raise ValidationError(
                "Receipt file size must be greater than zero."
            )

        return file_name, content_type

    # ==============================================================
    # STORAGE KEY
    # ==============================================================

    @staticmethod
    def _build_storage_key(
        *,
        expense_id: str,
        receipt_id: str,
        file_name: str,
    ) -> str:
        """
        Generate a deterministic internal storage key.

        Original filename is NOT trusted as the object identity.
        """

        extension = ""

        if "." in file_name:
            extension = (
                "."
                + file_name.rsplit(
                    ".",
                    1,
                )[-1]
                .lower()
            )

        return (
            f"receipts/"
            f"{expense_id}/"
            f"{receipt_id}"
            f"{extension}"
        )

    # ==============================================================
    # CREATE RECEIPT UPLOAD
    # ==============================================================

    async def create_upload(
    self,
    *,
    expense_id: str,
    receipt: ReceiptCreate,
) -> Receipt:
        """
        Create a receipt upload session.

        This operation does NOT upload file bytes.

        It:
            1. Validates the expense.
            2. Validates the parent claim.
            3. Validates file metadata.
            4. Generates a receipt ID.
            5. Generates the private object-storage key.
            6. Creates the receipt database record.

        The client uploads the actual file directly to MinIO
        using a presigned URL.
        """

        # ==============================================================
        # 1. VALIDATE EXPENSE
        # ==============================================================

        expense = await self._get_expense(
            expense_id,
        )

        # ==============================================================
        # 2. VALIDATE CLAIM LIFECYCLE
        # ==============================================================

        self._validate_claim_is_editable(
            expense,
        )

        # ==============================================================
        # 3. VALIDATE FILE METADATA
        # ==============================================================

        file_name, content_type = self._validate_file_metadata(
            file_name=receipt.file_name,
            content_type=receipt.content_type,
            file_size=receipt.file_size,
        )

        # ==============================================================
        # 4. GENERATE RECEIPT ID
        # ==============================================================

        receipt_id = generate_receipt_id()

        # ==============================================================
        # 5. GENERATE OBJECT STORAGE KEY
        # ==============================================================

        storage_key = self._build_storage_key(
            expense_id=expense.id,
            receipt_id=receipt_id,
            file_name=file_name,
        )

        # ==============================================================
        # 6. CREATE DATABASE RECORD
        # ==============================================================

        receipt_model = ReceiptModel(
            id=receipt_id,
            expense_id=expense.id,

            # File metadata
            file_name=file_name,
            content_type=content_type,
            file_size=receipt.file_size,

            # Object storage
            bucket_name=self._storage.bucket_name,
            object_key=storage_key,

            # Upload lifecycle
            upload_status="UPLOAD_PENDING",
            uploaded_at=None,

            # Multipart lifecycle
            multipart_upload_id=None,

            # OCR / processing
            processing_status="PENDING",
            processing_error=None,
            text_extracted=None,
            confidence_score=None,
            ocr_meta=None,

            # Validation
            validation_status="PENDING",
            validation_error=None,
            validated_at=None,

            # Processing timestamp
            processed_at=None,
        )

        # ==============================================================
        # 7. PERSIST
        # ==============================================================

        await self._repository.create(
            receipt_model,
        )

        # ==============================================================
        # 8. RETURN PERSISTED RECORD
        # ==============================================================

        created_receipt = await self._repository.get_by_id(
            receipt_id,
        )

        if created_receipt is None:
            raise ResourceNotFoundError(
                resource="Receipt",
                identifier=receipt_id,
            )

        return Receipt.model_validate(
            created_receipt,
        )
    # ==============================================================
    # SMALL FILE PRESIGNED URL
    # ==============================================================

    async def create_upload_url(self,*,receipt_id: str,) -> ReceiptUploadResponse:

        receipt_id = receipt_id.strip()

        if not receipt_id:
            raise ValidationError("Receipt ID is required.")

        receipt = await self._repository.get_by_id(receipt_id)

        if receipt is None:
            raise ResourceNotFoundError(resource="Receipt", identifier=receipt_id)

        # --------------------------------------------------------------
        # Validate receipt state
        # --------------------------------------------------------------

        if receipt.upload_status != ReceiptUploadStatus.UPLOAD_PENDING:
            raise ValidationError(f"Receipt '{receipt_id}' is not waiting for upload.")

        # --------------------------------------------------------------
        # Generate presigned URL
        # --------------------------------------------------------------

        upload = await self._storage.create_presigned_upload(
            object_key=receipt.object_key,
            content_type=receipt.content_type,
            file_size=receipt.file_size,
            expires_in=self._upload_url_expiry,
        )

        # --------------------------------------------------------------
        # Return upload information
        # --------------------------------------------------------------

        return ReceiptUploadResponse(
            receipt_id=receipt.id,
            object_key=receipt.object_key,
            bucket_name=receipt.bucket_name,
            method=upload.method,
            url=upload.url,
            fields=dict(upload.fields),
            file_field=upload.file_field,
            content_type=receipt.content_type,
            expires_in=upload.expires_in,
        )

    async def complete_upload(
        self,
        *,
        receipt_id: str,
    ) -> Receipt:
        """
        Mark a presigned direct upload as complete after the client
        uploaded the object to MinIO.
        """

        receipt = await self._get_receipt_model(receipt_id)

        if receipt.upload_status != ReceiptUploadStatus.UPLOAD_PENDING:
            raise ValidationError(
                f"Receipt '{receipt_id}' is not waiting for upload."
            )

        exists = await self._storage.exists(
            object_key=receipt.object_key,
        )

        if not exists:
            raise ValidationError(
                "Receipt file was not found in object storage. "
                "Upload the file before completing the upload."
            )

        receipt.upload_status = "UPLOAD_COMPLETE"
        receipt.uploaded_at = datetime.now(timezone.utc)
        receipt.processing_status = "PENDING"

        await self._session.flush()

        return Receipt.model_validate(receipt)

    # ==============================================================
    # INITIATE MULTIPART UPLOAD
    # ==============================================================

    async def initiate_multipart_upload(
        self,
        *,
        receipt_id: str,
    ) -> MultipartUpload:
        """
        Start a multipart upload for a large receipt.
        """

        receipt = await self._get_receipt_model(
            receipt_id,
        )

        self._validate_upload_state(
            receipt,
        )

        result = (
            await self._storage.initiate_multipart_upload(
                object_key=receipt.object_key,
                content_type=receipt.content_type,
            )
        )

        receipt.upload_status = "UPLOADING"

        receipt.multipart_upload_id = (
            result.upload_id
        )

        await self._session.flush()

        return result

    # ==============================================================
    # GENERATE MULTIPART PART URL
    # ==============================================================

    async def create_part_upload_url(
        self,
        *,
        receipt_id: str,
        part_number: int,
        expires_in: int = DEFAULT_URL_EXPIRATION,
    ) -> PresignedPart:
        """
        Generate a presigned URL for one multipart part.
        """

        receipt = await self._get_receipt_model(
            receipt_id,
        )

        self._validate_upload_state(
            receipt,
        )

        upload_id = (
            receipt.multipart_upload_id
        )

        if not upload_id:
            raise ValidationError(
                "Multipart upload has not been initialized."
            )

        if not 1 <= part_number <= self.MAX_PARTS:
            raise ValidationError(
                f"Part number must be between 1 "
                f"and {self.MAX_PARTS}."
            )

        self._validate_expiration(
            expires_in,
        )

        return (
            await self._storage.create_presigned_part_url(
                object_key=receipt.object_key,
                upload_id=upload_id,
                part_number=part_number,
                expires_in=expires_in,
            )
        )

    # ==============================================================
    # COMPLETE MULTIPART UPLOAD
    # ==============================================================

    async def complete_multipart_upload(
        self,
        *,
        receipt_id: str,
        parts: Sequence[CompletedPart],
    ) -> Receipt:
        """
        Complete a multipart upload.

        The client sends the ETag for every successfully uploaded
        part.
        """

        receipt = await self._get_receipt_model(
            receipt_id,
        )

        self._validate_upload_state(
            receipt,
        )

        upload_id = (
            receipt.multipart_upload_id
        )

        if not upload_id:
            raise ValidationError(
                "Multipart upload has not been initialized."
            )

        if not parts:
            raise ValidationError(
                "At least one uploaded part is required."
            )

        # ----------------------------------------------------------
        # Validate parts
        # ----------------------------------------------------------

        part_numbers = [
            part.part_number
            for part in parts
        ]

        if len(part_numbers) != len(
            set(part_numbers)
        ):
            raise ValidationError(
                "Multipart part numbers must be unique."
            )

        if len(parts) > self.MAX_PARTS:
            raise ValidationError(
                f"Multipart upload cannot contain "
                f"more than {self.MAX_PARTS} parts."
            )

        # ----------------------------------------------------------
        # Complete object in MinIO
        # ----------------------------------------------------------

        result = (
            await self._storage.complete_multipart_upload(
                object_key=receipt.object_key,
                upload_id=upload_id,
                parts=parts,
            )
        )

        # ----------------------------------------------------------
        # Verify object exists
        # ----------------------------------------------------------

        exists = await self._storage.exists(
            object_key=receipt.object_key,
        )

        if not exists:
            raise ValidationError(
                "Multipart upload completed but "
                "the object could not be verified."
            )

        # ----------------------------------------------------------
        # Update DB
        # ----------------------------------------------------------

        receipt.upload_status = "UPLOAD_COMPLETE"

        receipt.multipart_upload_id = None

        receipt.uploaded_at = datetime.now(
            timezone.utc,
        )

        # ----------------------------------------------------------
        # Processing starts AFTER upload
        # ----------------------------------------------------------

        receipt.processing_status = "PENDING"

        await self._session.flush()

        return Receipt.model_validate(
            receipt,
        )

    # ==============================================================
    # ABORT MULTIPART
    # ==============================================================

    async def abort_multipart_upload(
        self,
        *,
        receipt_id: str,
    ) -> None:
        """
        Abort an incomplete multipart upload.
        """

        receipt = await self._get_receipt_model(
            receipt_id,
        )

        upload_id = (
            receipt.multipart_upload_id
        )

        if not upload_id:
            raise ValidationError(
                "No active multipart upload exists."
            )

        await self._storage.abort_multipart_upload(
            object_key=receipt.object_key,
            upload_id=upload_id,
        )

        receipt.upload_status = "UPLOAD_FAILED"

        receipt.multipart_upload_id = None

        await self._session.flush()

    # ==============================================================
    # GET RECEIPT
    # ==============================================================

    async def get_by_id(
        self,
        receipt_id: str,
    ) -> Receipt:
        """
        Retrieve a receipt.
        """

        receipt = await self._get_receipt_model(
            receipt_id,
        )

        return Receipt.model_validate(
            receipt,
        )

    # ==============================================================
    # GET RECEIPTS BY EXPENSE
    # ==============================================================

    async def get_by_expense_id(
        self,
        *,
        expense_id: str,
        offset: int = 0,
        limit: int = 100,
    ) -> list[Receipt]:
        """
        Retrieve receipts belonging to an expense.
        """

        await self._get_expense(
            expense_id,
        )

        if offset < 0:
            raise ValidationError(
                "Offset cannot be negative."
            )

        if not 1 <= limit <= 100:
            raise ValidationError(
                "Limit must be between 1 and 100."
            )

        receipts = (
            await self._repository.get_by_expense_id(
                expense_id=expense_id,
                offset=offset,
                limit=limit,
            )
        )

        return [
            Receipt.model_validate(
                receipt,
            )
            for receipt in receipts
        ]

    # ==============================================================
    # DOWNLOAD URL
    # ==============================================================

    async def create_download_url(
        self,
        *,
        receipt_id: str,
        expires_in: int = DEFAULT_URL_EXPIRATION,
    ) -> str:
        """
        Generate a temporary download URL.

        The MinIO bucket remains private.
        """

        receipt = await self._get_receipt_model(
            receipt_id,
        )

        self._validate_expiration(
            expires_in,
        )

        if receipt.upload_status != "UPLOAD_COMPLETE":
            raise ValidationError(
                "Receipt is not available for download."
            )

        exists = await self._storage.exists(
            object_key=receipt.object_key,
        )

        if not exists:
            raise ResourceNotFoundError(
                resource="Receipt object",
                identifier=receipt_id,
            )

        return (
            await self._storage.create_presigned_download(
                object_key=receipt.object_key,
                expires_in=expires_in,
                file_name=receipt.file_name,
            )
        )

    # ==============================================================
    # DELETE
    # ==============================================================

    async def delete(
        self,
        *,
        receipt_id: str,
    ) -> None:
        """
        Delete receipt metadata and its object.

        If the upload is incomplete, abort the multipart upload
        first.
        """

        receipt = await self._get_receipt_model(
            receipt_id,
        )

        # ----------------------------------------------------------
        # Abort active multipart upload
        # ----------------------------------------------------------

        if receipt.multipart_upload_id:

            await self._storage.abort_multipart_upload(
                object_key=receipt.object_key,
                upload_id=receipt.multipart_upload_id,
            )

        # ----------------------------------------------------------
        # Delete object if it exists
        # ----------------------------------------------------------

        if await self._storage.exists(
            object_key=receipt.object_key,
        ):
            await self._storage.delete(
                object_key=receipt.object_key,
            )

        # ----------------------------------------------------------
        # Delete DB record
        # ----------------------------------------------------------

        await self._repository.delete(
            receipt,
        )

        await self._session.flush()

    # ==============================================================
    # INTERNAL: GET RECEIPT
    # ==============================================================

    async def _get_receipt_model(
        self,
        receipt_id: str,
    ) -> ReceiptModel:

        receipt_id = receipt_id.strip()

        if not receipt_id:
            raise ValidationError(
                "Receipt ID is required."
            )

        receipt = await self._repository.get_by_id(
            receipt_id,
        )

        if receipt is None:
            raise ResourceNotFoundError(
                resource="Receipt",
                identifier=receipt_id,
            )

        return receipt

    # ==============================================================
    # INTERNAL: UPLOAD STATE
    # ==============================================================

    @staticmethod
    def _validate_upload_state(receipt: ReceiptModel) -> None:
        """
        Ensure receipt is in a valid state for upload operations.
        """

        if receipt.upload_status == "UPLOAD_COMPLETE":
            raise ValidationError("Receipt has already been uploaded.")

        if receipt.upload_status == "UPLOAD_FAILED":
            raise ValidationError(
                "Receipt upload has failed. "
                "Create a new upload session."
            )

    # ==============================================================
    # INTERNAL: URL EXPIRATION
    # ==============================================================

    @classmethod
    def _validate_expiration(
        cls,
        expires_in: int,
    ) -> None:

        if not isinstance(expires_in, int):
            raise ValidationError(
                "URL expiration must be an integer number of seconds."
            )

        if not (
            1
            <= expires_in
            <= cls.MAX_URL_EXPIRATION
        ):
            raise ValidationError(
                "URL expiration must be between "
                "1 second and 1 hour."
            )