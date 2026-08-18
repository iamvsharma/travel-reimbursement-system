from __future__ import annotations
from datetime import datetime
from pydantic import Field

from app.domain.schemas.base import DomainSchema
from app.domain.schemas.enums import DecisionType

class HumanReviewCreate(DomainSchema):
    """
    Create a human review.

    reviewer_name is intentionally not accepted from the client.
    It should be resolved from the reviewer employee record.
    """

    reviewer_id: str = Field(...,min_length=1,max_length=50,)
    decision_override: DecisionType
    override_reason: str = Field( ..., min_length=1)


class HumanReview(DomainSchema):
    """
    Human review response.
    """

    id: int
    claim_id: str
    reviewer_id: str
    reviewer_name: str | None = None
    decision_override: DecisionType
    override_reason: str
    timestamp: datetime
