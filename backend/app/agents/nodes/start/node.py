from app.agents.lifecycle import transition_status
from app.agents.state.reimbursement import TravelReimbursementState
from app.agents.state.status import WorkflowStatus

class StartWorkflowNode:
    name = "start_workflow"

    async def __call__(self,state: TravelReimbursementState) -> dict:

        status = transition_status(state,WorkflowStatus.RUNNING)
        
        completed_nodes = list(state.get("completed_nodes", []))

        if self.name not in completed_nodes:
                completed_nodes.append(self.name)

        return {
            "status": status,
            "current_node": self.name,
            "completed_nodes": completed_nodes
        }