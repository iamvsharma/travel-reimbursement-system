from __future__ import annotations

from pydantic import Field
from typing import Any

from app.domain.schemas.base import DomainSchema

class ValidationResult(DomainSchema):
    """
    Result of an individual reimbursement policy validation rule.
    """

    rule_id: str = Field(...,min_length=1,max_length=100,)
    pass_status: bool
    target_value: Any = None
    limit_value: Any = None
    error_message: str | None = None


class DuplicateResult(DomainSchema):
    """
    Duplicate claim detection result.
    """

    is_duplicate: bool
    similarity_score: float = Field(...,ge=0.0,le=1.0)
    matched_claim_ids: list[str] = Field(default_factory=list,)
    duplicate_fields: list[str] = Field(default_factory=list,)