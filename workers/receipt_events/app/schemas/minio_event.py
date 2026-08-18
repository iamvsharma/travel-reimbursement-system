from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class MinIOUserIdentity(BaseModel):
    model_config = ConfigDict(extra="ignore")

    principal_id: str | None = Field(
        default=None,
        alias="principalId",
    )


class MinIORequestParameters(BaseModel):
    model_config = ConfigDict(extra="ignore")

    principal_id: str | None = Field(
        default=None,
        alias="principalId",
    )

    region: str | None = None
    source_ip_address: str | None = Field(
        default=None,
        alias="sourceIPAddress",
    )


class MinIOResponseElements(BaseModel):
    model_config = ConfigDict(extra="ignore")

    request_id: str | None = Field(
        default=None,
        alias="x-amz-request-id",
    )

    id_2: str | None = Field(
        default=None,
        alias="x-amz-id-2",
    )


class MinIOBucket(BaseModel):
    model_config = ConfigDict(extra="ignore")

    name: str
    arn: str | None = None


class MinIOObject(BaseModel):
    model_config = ConfigDict(extra="ignore")

    key: str
    size: int | None = None
    etag: str | None = Field(
        default=None,
        alias="eTag",
    )
    content_type: str | None = Field(
        default=None,
        alias="contentType",
    )
    sequencer: str | None = None


class MinIOS3(BaseModel):
    model_config = ConfigDict(extra="ignore")

    bucket: MinIOBucket
    object: MinIOObject


class MinIORecord(BaseModel):
    model_config = ConfigDict(extra="ignore")

    event_version: str | None = Field(
        default=None,
        alias="eventVersion",
    )

    event_source: str | None = Field(
        default=None,
        alias="eventSource",
    )

    event_time: datetime = Field(
        alias="eventTime",
    )

    event_name: str = Field(
        alias="eventName",
    )

    user_identity: MinIOUserIdentity | None = Field(
        default=None,
        alias="userIdentity",
    )

    request_parameters: MinIORequestParameters | None = Field(
        default=None,
        alias="requestParameters",
    )

    response_elements: MinIOResponseElements | None = Field(
        default=None,
        alias="responseElements",
    )

    s3: MinIOS3


class MinIOEvent(BaseModel):
    model_config = ConfigDict(extra="ignore")

    event_name: str = Field(
        alias="EventName",
    )

    key: str = Field(
        alias="Key",
    )

    records: list[MinIORecord] = Field(
        min_length=1,
        alias="Records",
    )