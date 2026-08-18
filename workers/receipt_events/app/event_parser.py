from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import unquote

from app.schemas.minio_event import MinIOEvent


@dataclass(frozen=True, slots=True)
class ReceiptUploadedEvent:
    bucket_name: str
    object_key: str
    size: int | None
    etag: str | None
    content_type: str | None
    event_name: str
    event_time: object
    sequencer: str | None


def parse_receipt_event(
    payload: bytes,
) -> ReceiptUploadedEvent:
    event = MinIOEvent.model_validate_json(payload)

    record = event.records[0]

    object_key = unquote(
        record.s3.object.key,
    )

    return ReceiptUploadedEvent(
        bucket_name=record.s3.bucket.name,
        object_key=object_key,
        size=record.s3.object.size,
        etag=record.s3.object.etag,
        content_type=record.s3.object.content_type,
        event_name=record.event_name,
        event_time=record.event_time,
        sequencer=record.s3.object.sequencer,
    )