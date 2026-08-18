from dataclasses import dataclass

@dataclass(frozen=True, slots=True)
class ReimbursementRunContext:
    """
    Runtime-only context.

    This is not persisted as workflow state.
    """

    workflow_id: str
    claim_id: str
    requested_by: str

    environment: str = "development"