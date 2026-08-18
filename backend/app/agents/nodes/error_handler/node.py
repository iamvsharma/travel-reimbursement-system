from app.agents.state.reimbursement import TravelReimbursementState
from app.agents.state.status import WorkflowStatus
async def workflow_error_handler(
    state: TravelReimbursementState,
) -> dict:

    return {
        "status": WorkflowStatus.FAILED,
        "current_node": "error_handler",
    }