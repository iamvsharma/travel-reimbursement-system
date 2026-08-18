from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping, Sequence


# ============================================================================
# DIRECT UPLOAD
# ============================================================================


@dataclass(frozen=True, slots=True)
class PresignedUpload:
    """
    Presigned direct upload instructions for object storage.

    Clients POST multipart form data directly to MinIO/S3 using
    the returned URL, hidden fields, and file field name.
    """

    url: str
    object_key: str
    expires_in: int
    method: str = "POST"
    fields: Mapping[str, str] = field(default_factory=dict)
    file_field: str = "file"


# ============================================================================
# MULTIPART UPLOAD
# ============================================================================


@dataclass(frozen=True, slots=True)
class MultipartUpload:
    """
    Multipart upload session.
    """

    upload_id: str
    object_key: str


@dataclass(frozen=True, slots=True)
class PresignedPart:
    """
    Presigned URL for uploading one multipart part.
    """

    part_number: int
    url: str
    expires_in: int


@dataclass(frozen=True, slots=True)
class CompletedPart:
    """
    Information returned by the client after uploading a part.
    """

    part_number: int
    etag: str


@dataclass(frozen=True, slots=True)
class CompletedUpload:
    """
    Result of a completed multipart upload.
    """

    object_key: str
    etag: str | None = None


# ============================================================================
# OBJECT STORAGE ABSTRACTION
# ============================================================================


class ObjectStorageService  :
    """
    Application-level object storage abstraction.

    ReceiptService depends on this class and does not know
    anything about MinIO, S3, boto3, or any other storage
    implementation.

    Supported operations:

        - direct presigned upload
        - multipart upload initialization
        - multipart part presigning
        - multipart completion
        - multipart abort
        - object existence
        - object deletion
        - presigned download
    """

    # ========================================================================
    # DIRECT UPLOAD
    # ========================================================================

    async def create_presigned_upload(
        self,
        *,
        object_key: str,
        content_type: str,
        file_size: int,
        expires_in: int = 900,
    ) -> PresignedUpload:
        """
        Generate presigned POST upload instructions for a normal upload.
        """

        raise NotImplementedError

    async def put_object(
        self,
        *,
        object_key: str,
        body: bytes,
        content_type: str,
    ) -> None:
        """
        Upload an object directly through the storage backend.
        """

        raise NotImplementedError

    # ========================================================================
    # MULTIPART UPLOAD
    # ========================================================================

    async def initiate_multipart_upload(
        self,
        *,
        object_key: str,
        content_type: str,
    ) -> MultipartUpload:
        """
        Initiate a multipart upload session.
        """

        raise NotImplementedError

    async def create_presigned_part_url(
        self,
        *,
        object_key: str,
        upload_id: str,
        part_number: int,
        expires_in: int = 900,
    ) -> PresignedPart:
        """
        Generate a presigned URL for one multipart part.
        """

        raise NotImplementedError

    async def complete_multipart_upload(
        self,
        *,
        object_key: str,
        upload_id: str,
        parts: Sequence[CompletedPart],
    ) -> CompletedUpload:
        """
        Complete a multipart upload.
        """

        raise NotImplementedError

    async def abort_multipart_upload(
        self,
        *,
        object_key: str,
        upload_id: str,
    ) -> None:
        """
        Abort an incomplete multipart upload.
        """

        raise NotImplementedError

    # ========================================================================
    # OBJECT OPERATIONS
    # ========================================================================

    async def delete(
        self,
        *,
        object_key: str,
    ) -> None:
        """
        Delete an object from storage.
        """

        raise NotImplementedError

    async def exists(
        self,
        *,
        object_key: str,
    ) -> bool:
        """
        Check whether an object exists.
        """

        raise NotImplementedError

    # ========================================================================
    # DOWNLOAD
    # ========================================================================

    async def create_presigned_download(
        self,
        *,
        object_key: str,
        expires_in: int = 900,
        file_name: str | None = None,
    ) -> str:
        """
        Generate a presigned GET URL for downloading an object.
        """

        raise NotImplementedError