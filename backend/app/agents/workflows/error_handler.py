from __future__ import annotations

from langgraph.errors import NodeError
from app.agents.state.reimbursement import TravelReimbursementState
from app.agents.state.status import WorkflowStatus


def handle_node_error(state: TravelReimbursementState, error: NodeError) -> dict:
    underlying_error = error.error
    existing_errors = list(state.get("errors", []))
    existing_errors.append(str(underlying_error))

    return {
        "status": WorkflowStatus.FAILED,
        "current_node": error.node,
        "errors": existing_errors,
    }