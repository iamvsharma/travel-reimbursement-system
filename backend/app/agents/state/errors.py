from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class WorkflowErrorInfo(BaseModel):
    node: str
    error_type: str
    message: str
    retryable: bool
    attempt: int
    timestamp: datetime
    category: Literal[
        "business",
        "infrastructure",
        "timeout",
        "unknown",
    ]