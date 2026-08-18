from app.agents.state.status import WorkflowStatus
from app.agents.state.reimbursement import TravelReimbursementState


ALLOWED_TRANSITIONS: dict[WorkflowStatus,set[WorkflowStatus]] = {
    WorkflowStatus.CREATED: {
        WorkflowStatus.RUNNING,
    },

    WorkflowStatus.RUNNING: {
        WorkflowStatus.COMPLETED,
        WorkflowStatus.FAILED,
        WorkflowStatus.HUMAN_REVIEW,
    },

    WorkflowStatus.HUMAN_REVIEW: {
        WorkflowStatus.RUNNING,
        WorkflowStatus.COMPLETED,
        WorkflowStatus.FAILED,
    },

    WorkflowStatus.COMPLETED: set(),

    WorkflowStatus.FAILED: set(),
}

def validate_transition(current: WorkflowStatus, target: WorkflowStatus):
    if current == target:
        return
    
    allowed_targets = ALLOWED_TRANSITIONS.get(current,set())
    
    if target not in allowed_targets:
        raise ValueError(
            "Invalid workflow status transition: "
            f"{current.value} -> {target.value}"
        )
        
def transition_status(
    state: TravelReimbursementState,
    target: WorkflowStatus,
) -> WorkflowStatus:

    current = state.get(
        "status",
        WorkflowStatus.CREATED,
    )

    validate_transition(
        current=current,
        target=target,
    )

    return target