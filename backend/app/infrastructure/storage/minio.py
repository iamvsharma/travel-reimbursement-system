from __future__ import annotations

import asyncio
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Sequence

import boto3
from botocore.client import Config as BotoConfig
from botocore.exceptions import BotoCoreError, ClientError

from app.services.storage import (
    CompletedPart,
    CompletedUpload,
    MultipartUpload,
    ObjectStorageService,
    PresignedPart,
    PresignedUpload,
)


class MinioStorageService(ObjectStorageService):
    """
    Production-grade MinIO/S3-compatible object storage service.

    MinIO exposes an S3-compatible API, therefore boto3 is used
    for object storage operations.

    boto3 is synchronous, so all blocking operations are executed
    through a ThreadPoolExecutor to avoid blocking FastAPI's
    asyncio event loop.

    Supported operations:

        - Ensure bucket exists
        - Presigned single-part upload
        - Multipart upload initiation
        - Presigned multipart part upload
        - Multipart completion
        - Multipart abortion
        - Object existence check
        - Object deletion
        - Presigned download
    """

    def __init__(
        self,
        *,
        endpoint: str,
        access_key: str,
        secret_key: str,
        bucket_name: str,
        secure: bool = False,
        region: str = "us-east-1",
        max_workers: int = 10,
    ) -> None:

        # ==============================================================
        # CONFIGURATION
        # ==============================================================

        if not endpoint.strip():
            raise ValueError(
                "MinIO endpoint is required."
            )

        if not access_key.strip():
            raise ValueError(
                "MinIO access key is required."
            )

        if not secret_key.strip():
            raise ValueError(
                "MinIO secret key is required."
            )

        if not bucket_name.strip():
            raise ValueError(
                "MinIO bucket name is required."
            )

        if max_workers < 1:
            raise ValueError(
                "max_workers must be greater than zero."
            )

        self._endpoint = (
            endpoint
            if endpoint.startswith(
                ("http://", "https://")
            )
            else (
                f"{'https' if secure else 'http'}://"
                f"{endpoint}"
            )
        ).rstrip("/")

        self._bucket_name = bucket_name.strip()
        self._region = region

        # ==============================================================
        # EXECUTOR
        # ==============================================================

        self._executor = ThreadPoolExecutor(
            max_workers=max_workers,
            thread_name_prefix="minio-storage",
        )

        # ==============================================================
        # BOTO3 CLIENT
        # ==============================================================

        self._client = boto3.client(
            "s3",
            endpoint_url=self._endpoint,
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
            region_name=region,
            config=BotoConfig(
                signature_version="s3v4",
                max_pool_connections=max_workers,
                s3={
                    "addressing_style": "path",
                },
                request_checksum_calculation="when_required",
                response_checksum_validation="when_required",
                retries={
                    "max_attempts": 3,
                    "mode": "adaptive",
                },
            ),
        )

    # ==============================================================
    # PROPERTIES
    # ==============================================================

    @property
    def bucket_name(self) -> str:
        """
        Return the configured MinIO bucket name.

        Exposed as a read-only property so application services
        can persist the bucket name without accessing the private
        implementation attribute.
        """

        return self._bucket_name

    @property
    def endpoint(self) -> str:
        """
        Return the configured MinIO endpoint.
        """

        return self._endpoint

    # ==============================================================
    # INTERNAL EXECUTOR
    # ==============================================================

    async def _run(
        self,
        func: Any,
        /,
        *args: Any,
        **kwargs: Any,
    ) -> Any:
        """
        Execute a blocking boto3 operation outside
        the asyncio event loop.
        """

        loop = asyncio.get_running_loop()

        return await loop.run_in_executor(
            self._executor,
            lambda: func(
                *args,
                **kwargs,
            ),
        )

    # ==============================================================
    # BUCKET
    # ==============================================================

    async def ensure_bucket(self) -> None:
        """
        Ensure the configured bucket exists.

        This should normally be called during application startup.
        """

        try:
            await self._run(
                self._client.head_bucket,
                Bucket=self._bucket_name,
            )

        except ClientError as exc:

            error_code = (
                exc.response
                .get("Error", {})
                .get("Code")
            )

            if error_code not in {
                "404",
                "NoSuchBucket",
            }:
                raise RuntimeError(
                    "Unable to access MinIO bucket "
                    f"'{self._bucket_name}'."
                ) from exc

            try:
                await self._run(
                    self._client.create_bucket,
                    Bucket=self._bucket_name,
                )

            except (
                ClientError,
                BotoCoreError,
            ) as create_exc:
                raise RuntimeError(
                    "Failed to create MinIO bucket "
                    f"'{self._bucket_name}'."
                ) from create_exc

    # ==============================================================
    # SMALL / NORMAL FILE UPLOAD
    # ==============================================================

    async def create_presigned_upload(
        self,
        *,
        object_key: str,
        content_type: str,
        file_size: int,
        expires_in: int = 900,
    ) -> PresignedUpload:
        """
        Generate a presigned POST upload for direct client-to-MinIO uploads.

        The client sends multipart form data to the returned URL and includes
        every field from ``fields`` plus the file under ``file_field``.
        """

        self._validate_storage_key(object_key)
        self._validate_expiration(expires_in)

        if not content_type.strip():
            raise ValueError(
                "content_type is required."
            )

        if file_size <= 0:
            raise ValueError(
                "file_size must be greater than zero."
            )

        try:
            post = await self._run(
                self._client.generate_presigned_post,
                Bucket=self._bucket_name,
                Key=object_key,
                Fields={
                    "Content-Type": content_type,
                },
                Conditions=[
                    {"Content-Type": content_type},
                    [
                        "content-length-range",
                        file_size,
                        file_size,
                    ],
                ],
                ExpiresIn=expires_in,
            )

        except (
            ClientError,
            BotoCoreError,
        ) as exc:
            raise RuntimeError(
                "Failed to generate presigned upload URL."
            ) from exc

        url = post.get("url")
        fields = post.get("fields")

        if not url or not fields:
            raise RuntimeError(
                "MinIO did not return presigned POST upload data."
            )

        return PresignedUpload(
            url=url,
            object_key=object_key,
            expires_in=expires_in,
            method="POST",
            fields=dict(fields),
            file_field="file",
        )

    async def put_object(
        self,
        *,
        object_key: str,
        body: bytes,
        content_type: str,
    ) -> None:
        """
        Upload an object directly to MinIO.
        """

        self._validate_storage_key(object_key)

        if not body:
            raise ValueError(
                "Upload body must not be empty."
            )

        if not content_type.strip():
            raise ValueError(
                "content_type is required."
            )

        try:
            await self._run(
                self._client.put_object,
                Bucket=self._bucket_name,
                Key=object_key,
                Body=body,
                ContentType=content_type,
            )

        except (
            ClientError,
            BotoCoreError,
        ) as exc:
            raise RuntimeError(
                f"Failed to upload object '{object_key}'."
            ) from exc

    # ==============================================================
    # INITIATE MULTIPART
    # ==============================================================

    async def initiate_multipart_upload(
        self,
        *,
        object_key: str,
        content_type: str,
    ) -> MultipartUpload:
        """
        Initiate an S3 multipart upload.
        """

        self._validate_storage_key(object_key)

        if not content_type.strip():
            raise ValueError(
                "content_type is required."
            )

        try:
            response = await self._run(
                self._client.create_multipart_upload,
                Bucket=self._bucket_name,
                Key=object_key,
                ContentType=content_type,
            )

        except (
            ClientError,
            BotoCoreError,
        ) as exc:
            raise RuntimeError(
                "Failed to initiate multipart upload."
            ) from exc

        upload_id = response.get(
            "UploadId",
        )

        if not upload_id:
            raise RuntimeError(
                "MinIO did not return a multipart upload ID."
            )

        return MultipartUpload(
            upload_id=upload_id,
            object_key=object_key,
        )

    # ==============================================================
    # PRESIGNED PART
    # ==============================================================

    async def create_presigned_part_url(
        self,
        *,
        object_key: str,
        upload_id: str,
        part_number: int,
        expires_in: int = 900,
    ) -> PresignedPart:
        """
        Generate a presigned URL for a multipart part.
        """

        self._validate_storage_key(object_key)

        self._validate_expiration(expires_in)

        if not upload_id.strip():
            raise ValueError(
                "upload_id is required."
            )

        if not 1 <= part_number <= 10_000:
            raise ValueError(
                "part_number must be between "
                "1 and 10000."
            )

        try:
            url = await self._run(
                self._client.generate_presigned_url,
                "upload_part",
                Params={
                    "Bucket": self._bucket_name,
                    "Key": object_key,
                    "UploadId": upload_id,
                    "PartNumber": part_number,
                },
                ExpiresIn=expires_in,
                HttpMethod="PUT",
            )

        except (
            ClientError,
            BotoCoreError,
        ) as exc:
            raise RuntimeError(
                "Failed to generate multipart "
                "presigned URL."
            ) from exc

        return PresignedPart(
            part_number=part_number,
            url=url,
            expires_in=expires_in,
        )

    # ==============================================================
    # COMPLETE MULTIPART
    # ==============================================================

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

        self._validate_storage_key(object_key)

        if not upload_id.strip():
            raise ValueError(
                "upload_id is required."
            )

        if not parts:
            raise ValueError(
                "At least one completed part is required."
            )

        normalized_parts = sorted(
            parts,
            key=lambda part: part.part_number,
        )

        seen_part_numbers: set[int] = set()

        multipart_parts: list[
            dict[str, object]
        ] = []

        for part in normalized_parts:

            if not 1 <= part.part_number <= 10_000:
                raise ValueError(
                    "Invalid multipart part number."
                )

            if part.part_number in seen_part_numbers:
                raise ValueError(
                    f"Duplicate part number: "
                    f"{part.part_number}"
                )

            if not part.etag.strip():
                raise ValueError(
                    f"Missing ETag for part "
                    f"{part.part_number}."
                )

            seen_part_numbers.add(
                part.part_number,
            )

            multipart_parts.append(
                {
                    "ETag": part.etag,
                    "PartNumber": part.part_number,
                }
            )

        try:
            response = await self._run(
                self._client.complete_multipart_upload,
                Bucket=self._bucket_name,
                Key=object_key,
                UploadId=upload_id,
                MultipartUpload={
                    "Parts": multipart_parts,
                },
            )

        except (
            ClientError,
            BotoCoreError,
        ) as exc:
            raise RuntimeError(
                "Failed to complete multipart upload."
            ) from exc

        return CompletedUpload(
            object_key=object_key,
            etag=response.get("ETag"),
        )

    # ==============================================================
    # ABORT MULTIPART
    # ==============================================================

    async def abort_multipart_upload(
        self,
        *,
        object_key: str,
        upload_id: str,
    ) -> None:
        """
        Abort an incomplete multipart upload.
        """

        self._validate_storage_key(object_key)

        if not upload_id.strip():
            raise ValueError(
                "upload_id is required."
            )

        try:
            await self._run(
                self._client.abort_multipart_upload,
                Bucket=self._bucket_name,
                Key=object_key,
                UploadId=upload_id,
            )

        except (
            ClientError,
            BotoCoreError,
        ) as exc:
            raise RuntimeError(
                "Failed to abort multipart upload."
            ) from exc

    # ==============================================================
    # EXISTS
    # ==============================================================

    async def exists(
        self,
        *,
        object_key: str,
    ) -> bool:
        """
        Check whether an object exists in MinIO.
        """

        self._validate_storage_key(object_key)

        try:
            await self._run(
                self._client.head_object,
                Bucket=self._bucket_name,
                Key=object_key,
            )

            return True

        except ClientError as exc:

            error_code = (
                exc.response
                .get("Error", {})
                .get("Code")
            )

            if error_code in {
                "404",
                "NoSuchKey",
                "NotFound",
            }:
                return False

            raise RuntimeError(
                f"Failed to check object "
                f"'{object_key}'."
            ) from exc

    # ==============================================================
    # DELETE
    # ==============================================================

    async def delete(
        self,
        *,
        object_key: str,
    ) -> None:
        """
        Delete an object from MinIO.
        """

        self._validate_storage_key(object_key)

        try:
            await self._run(
                self._client.delete_object,
                Bucket=self._bucket_name,
                Key=object_key,
            )

        except (
            ClientError,
            BotoCoreError,
        ) as exc:
            raise RuntimeError(
                f"Failed to delete object "
                f"'{object_key}'."
            ) from exc

    # ==============================================================
    # PRESIGNED DOWNLOAD
    # ==============================================================

    async def create_presigned_download(
        self,
        *,
        object_key: str,
        expires_in: int = 900,
        file_name: str | None = None,
    ) -> str:
        """
        Generate a temporary download URL.

        The MinIO bucket remains private.
        """

        self._validate_storage_key(object_key)

        self._validate_expiration(expires_in)

        params: dict[str, object] = {
            "Bucket": self._bucket_name,
            "Key": object_key,
        }

        if file_name:
            safe_name = (
                file_name
                .replace('"', "")
                .replace("\r", "")
                .replace("\n", "")
            )

            params[
                "ResponseContentDisposition"
            ] = (
                f'attachment; filename="{safe_name}"'
            )

        try:
            return await self._run(
                self._client.generate_presigned_url,
                "get_object",
                Params=params,
                ExpiresIn=expires_in,
                HttpMethod="GET",
            )

        except (
            ClientError,
            BotoCoreError,
        ) as exc:
            raise RuntimeError(
                "Failed to generate download URL."
            ) from exc

    # ==============================================================
    # VALIDATION
    # ==============================================================

    @staticmethod
    def _validate_storage_key(
        storage_key: str,
    ) -> None:
        """
        Validate an object-storage key.

        Storage keys must be relative object paths and must
        not contain unsafe path traversal components.
        """

        if not storage_key.strip():
            raise ValueError(
                "storage_key is required."
            )

        normalized = storage_key.strip()

        if normalized.startswith("/"):
            raise ValueError(
                "storage_key must be relative."
            )

        if "\x00" in normalized:
            raise ValueError(
                "storage_key contains an invalid null byte."
            )

        if any(
            part == ".."
            for part in normalized.split("/")
        ):
            raise ValueError(
                "storage_key contains an invalid path."
            )

    @staticmethod
    def _validate_expiration(
        expires_in: int,
    ) -> None:
        """
        Validate presigned URL expiration.

        Maximum is 7 days.
        """

        if not 1 <= expires_in <= 604_800:
            raise ValueError(
                "expires_in must be between "
                "1 second and 7 days."
            )

    # ==============================================================
    # SHUTDOWN
    # ==============================================================

    def close(self) -> None:
        """
        Shutdown the internal thread pool.
        """

        self._executor.shutdown(
            wait=True,
            cancel_futures=True,
        )