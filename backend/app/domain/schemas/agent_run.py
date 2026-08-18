from __future__ import annotations

from pydantic import Field

from app.domain.schemas.base import DomainSchema
from app.domain.schemas.enums import AgentStatus

class AgentRun(DomainSchema):
    """
    Execution record for an individual MAS agent.
    """

    agent_name: str = Field(...,min_length=1,max_length=100, )
    status: AgentStatus
    action: str = Field( ..., min_length=1, max_length=255)
    tool_executed: str | None = Field( default=None, max_length=100 )
    evidence_reference: str | None = Field(default=None, max_length=255)
    duration_ms: int = Field(..., ge=0)
    result: str | None = None
