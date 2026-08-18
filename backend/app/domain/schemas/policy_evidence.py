from __future__ import annotations
from datetime import date
from pydantic import Field

from app.domain.schemas.base import DomainSchema

class PolicyEvidence(DomainSchema):
    """
    Policy evidence supporting an automated decision.
    """

    policy_id: str = Field(...,min_length=1,max_length=50,)
    version: str = Field(...,min_length=1,max_length=20,)
    section: str = Field(...,min_length=1,max_length=100, )
    source: str = Field(...,min_length=1,max_length=255)
    content: str = Field(...,min_length=1,)
    effective_date: date