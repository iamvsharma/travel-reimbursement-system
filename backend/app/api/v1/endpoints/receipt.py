from __future__ import annotations

from fastapi import APIRouter, Depends, Path, Query, status

from app.api.dependencies import get_receipt_service
from app.domain.schemas.receipt import (
    MultipartCompleteRequest,
    MultipartPartUploadResponse,
    MultipartUploadResponse,
    Receipt,
    ReceiptCreate,
    ReceiptUploadResponse,
)
from app.services.receipt import ReceiptService
from app.services.storage import CompletedPart


router = APIRouter(
    prefix="/receipts",
    tags=["Receipts"],
)


# ============================================================================
# CREATE RECEIPT UPLOAD SESSION
# ============================================================================


@router.post(
    "/expenses/{expense_id}",
    response_model=Receipt,
    status_code=status.HTTP_201_CREATED,
    summary="Create receipt upload session",
)
async def create_receipt(
    receipt: ReceiptCreate,
    expense_id: str = Path(
        ...,
        description="Expense to which the receipt belongs.",
    ),
    service: ReceiptService = Depends(
        get_receipt_service,
    ),
) -> Receipt:
    """
    Create a receipt upload session.

    This endpoint does NOT upload the file.

    It:

    - validates the expense
    - validates that the claim is editable
    - validates file metadata
    - generates the receipt ID
    - generates the storage key
    - creates the receipt database record

    The client then uses the returned receipt ID to request
    a presigned upload URL.
    """

    return await service.create_upload(
        expense_id=expense_id,
        receipt=receipt,
    )


# ============================================================================
# SMALL FILE — PRESIGNED UPLOAD URL
# ============================================================================


@router.post(
    "/{receipt_id}/upload-url",
    response_model=ReceiptUploadResponse,
    status_code=status.HTTP_200_OK,
    summary="Generate receipt upload URL",
)
async def create_upload_url(receipt_id: str = Path(...,description="Receipt identifier.",), service: ReceiptService = Depends(get_receipt_service),
) -> ReceiptUploadResponse:
    """
    Generate a presigned POST upload for a normal/small receipt.

    The client uploads directly to MinIO using multipart form data:

    - POST to the returned ``url``
    - Include every entry from ``fields`` as form fields
    - Add the file last under ``file_field``
    - Then call ``POST /receipts/{receipt_id}/upload-complete``

    FastAPI does not receive the file bytes.
    """

    result = await service.create_upload_url(
        receipt_id=receipt_id,
    )
    
    return result


@router.post(
    "/{receipt_id}/upload-complete",
    response_model=Receipt,
    status_code=status.HTTP_200_OK,
    summary="Complete presigned receipt upload",
)
async def complete_receipt_upload(
    receipt_id: str = Path(
        ...,
        description="Receipt identifier.",
    ),
    service: ReceiptService = Depends(get_receipt_service),
) -> Receipt:
    """
    Verify a presigned upload in MinIO and mark the receipt complete.
    """

    return await service.complete_upload(
        receipt_id=receipt_id,
    )


# ============================================================================
# LARGE FILE — INITIATE MULTIPART UPLOAD
# ============================================================================


@router.post(
    "/{receipt_id}/multipart",
    response_model=MultipartUploadResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Initiate multipart receipt upload",
)
async def initiate_multipart_upload(
    receipt_id: str = Path(
        ...,
        description="Receipt identifier.",
    ),
    service: ReceiptService = Depends(
        get_receipt_service,
    ),
) -> MultipartUploadResponse:
    """
    Initiate a multipart upload for a large receipt.

    The response contains the upload ID required to
    generate presigned URLs for individual parts.
    """

    result = await service.initiate_multipart_upload(
        receipt_id=receipt_id,
    )

    return MultipartUploadResponse(
        receipt_id=receipt_id,
        upload_id=result.upload_id,
        storage_key=result.storage_key,
    )


# ============================================================================
# LARGE FILE — PRESIGNED PART URL
# ============================================================================


@router.post(
    "/{receipt_id}/multipart/parts/{part_number}",
    response_model=MultipartPartUploadResponse,
    status_code=status.HTTP_200_OK,
    summary="Generate multipart part upload URL",
)
async def create_multipart_part_url(
    receipt_id: str = Path(
        ...,
        description="Receipt identifier.",
    ),
    part_number: int = Path(
        ...,
        ge=1,
        le=10_000,
        description="Multipart part number.",
    ),
    expires_in: int = Query(
        900,
        ge=1,
        le=3600,
        description="Presigned URL lifetime in seconds.",
    ),
    service: ReceiptService = Depends(
        get_receipt_service,
    ),
) -> MultipartPartUploadResponse:
    """
    Generate a presigned URL for one multipart part.

    The client uploads the part directly to MinIO.

    A failed part can be retried without re-uploading
    the other parts.
    """

    result = await service.create_part_upload_url(
        receipt_id=receipt_id,
        part_number=part_number,
        expires_in=expires_in,
    )

    # The service currently returns a PresignedPart.
    # The upload_id is required by the API response, so retrieve
    # the receipt if necessary in a future refinement.
    #
    # For the current service contract, the upload ID is maintained
    # internally by the service.

    return MultipartPartUploadResponse(
        receipt_id=receipt_id,
        upload_id="",
        part_number=result.part_number,
        upload_url=result.url,
        expires_in=result.expires_in,
    )


# ============================================================================
# LARGE FILE — COMPLETE MULTIPART UPLOAD
# ============================================================================


@router.post(
    "/{receipt_id}/multipart/complete",
    response_model=Receipt,
    status_code=status.HTTP_200_OK,
    summary="Complete multipart receipt upload",
)
async def complete_multipart_upload(
    payload: MultipartCompleteRequest,
    receipt_id: str = Path(
        ...,
        description="Receipt identifier.",
    ),
    service: ReceiptService = Depends(
        get_receipt_service,
    ),
) -> Receipt:
    """
    Complete a multipart upload.

    The client sends the part number and ETag returned
    by MinIO for every successfully uploaded part.

    After successful completion:

        UPLOADING
            ↓
        UPLOAD_COMPLETE
            ↓
        OCR / processing can begin
    """

    parts = [
        CompletedPart(
            part_number=part.part_number,
            etag=part.etag,
        )
        for part in payload.parts
    ]

    return await service.complete_multipart_upload(
        receipt_id=receipt_id,
        parts=parts,
    )


# ============================================================================
# LARGE FILE — ABORT MULTIPART UPLOAD
# ============================================================================


@router.delete(
    "/{receipt_id}/multipart",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Abort multipart receipt upload",
)
async def abort_multipart_upload(
    receipt_id: str = Path(
        ...,
        description="Receipt identifier.",
    ),
    service: ReceiptService = Depends(
        get_receipt_service,
    ),
) -> None:
    """
    Abort an incomplete multipart upload.

    This releases the incomplete object from MinIO.
    """

    await service.abort_multipart_upload(
        receipt_id=receipt_id,
    )


# ============================================================================
# GET RECEIPT
# ============================================================================


@router.get(
    "/{receipt_id}",
    response_model=Receipt,
    status_code=status.HTTP_200_OK,
    summary="Get receipt",
)
async def get_receipt(
    receipt_id: str = Path(
        ...,
        description="Receipt identifier.",
    ),
    service: ReceiptService = Depends(
        get_receipt_service,
    ),
) -> Receipt:
    """
    Retrieve receipt metadata and processing status.
    """

    return await service.get_by_id(
        receipt_id,
    )


# ============================================================================
# GET RECEIPTS FOR EXPENSE
# ============================================================================


@router.get(
    "/expenses/{expense_id}",
    response_model=list[Receipt],
    status_code=status.HTTP_200_OK,
    summary="List receipts for expense",
)
async def get_expense_receipts(
    expense_id: str = Path(
        ...,
        description="Expense identifier.",
    ),
    offset: int = Query(
        0,
        ge=0,
    ),
    limit: int = Query(
        100,
        ge=1,
        le=100,
    ),
    service: ReceiptService = Depends(
        get_receipt_service,
    ),
) -> list[Receipt]:
    """
    Retrieve all receipts belonging to an expense.
    """

    return await service.get_by_expense_id(
        expense_id=expense_id,
        offset=offset,
        limit=limit,
    )


# ============================================================================
# DOWNLOAD URL
# ============================================================================


@router.get(
    "/{receipt_id}/download",
    status_code=status.HTTP_200_OK,
    summary="Generate receipt download URL",
)
async def create_download_url(
    receipt_id: str = Path(
        ...,
        description="Receipt identifier.",
    ),
    expires_in: int = Query(
        900,
        ge=1,
        le=3600,
        description="Download URL lifetime in seconds.",
    ),
    service: ReceiptService = Depends(
        get_receipt_service,
    ),
) -> dict[str, object]:
    """
    Generate a temporary presigned download URL.

    The MinIO bucket remains private.
    """

    url = await service.create_download_url(
        receipt_id=receipt_id,
        expires_in=expires_in,
    )

    return {
        "receipt_id": receipt_id,
        "download_url": url,
        "expires_in": expires_in,
    }


# ============================================================================
# DELETE RECEIPT
# ============================================================================


@router.delete(
    "/{receipt_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete receipt",
)
async def delete_receipt(
    receipt_id: str = Path(
        ...,
        description="Receipt identifier.",
    ),
    service: ReceiptService = Depends(
        get_receipt_service,
    ),
) -> None:
    """
    Delete receipt metadata and the corresponding
    object from MinIO.
    """

    await service.delete(
        receipt_id=receipt_id,
    )