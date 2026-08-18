from app.agents.state.reimbursement import TravelReimbursementState
from app.agents.state.status import WorkflowStatus
from app.agents.lifecycle import transition_status

class FinalizeWorkflowNode:
    name = "finalize"
    async def __call__(self,state: TravelReimbursementState) -> dict:
        status = transition_status(state,WorkflowStatus.COMPLETED)
        completed_nodes = list(state.get("completed_nodes", []))

        if "finalize" not in completed_nodes:
                completed_nodes.append("finalize")
        
        return {
            "status": status,
            "current_node": "finalize",
            "completed_nodes": completed_nodes
        }