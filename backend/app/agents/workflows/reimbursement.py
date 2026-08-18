from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.graph import END, START, StateGraph
from app.agents.nodes.intake.node import IntakeNode
from app.agents.nodes.finalize.node import FinalizeWorkflowNode
from app.agents.nodes.error_handler.node import workflow_error_handler
from app.agents.state.reimbursement import TravelReimbursementState
from app.agents.state.status import WorkflowStatus
from app.agents.policies.retry import reimbursement_retry_policy
from app.agents.workflows.error_handler import handle_node_error
from app.agents.nodes.start.node import StartWorkflowNode
from app.core.observability.node import ObservedNode

def build_reimbursement_graph(*, intake_node: IntakeNode, checkpointer = AsyncPostgresSaver):
    """
    Build the Phase 3 reimbursement graph.

    Current graph intentionally contains only
    the deterministic intake node.
    """
    
    observed_start = ObservedNode(name="start_workflow", handler=StartWorkflowNode())
    observed_intake = ObservedNode( name="intake", handler=intake_node)
    observed_finalize = ObservedNode(name="finalize",handler=FinalizeWorkflowNode())
    
    builder = StateGraph(TravelReimbursementState)
    builder.add_node("start_workflow",observed_start)
    builder.add_node("intake", observed_intake, retry_policy=reimbursement_retry_policy(), timeout=30.0)
    builder.add_node("finalize", observed_finalize)
    
    # builder.add_node("error_handler",workflow_error_handler)
    
    builder.add_edge(START,"start_workflow",)
    builder.add_edge("start_workflow","intake")
    builder.add_conditional_edges("intake", route_after_intake, {"finalize": 'finalize', "end": END})
    builder.add_edge("finalize",END)

    return builder.compile(checkpointer=checkpointer)

def route_after_intake(state) -> str:
    status = state.get("status")
    if status == WorkflowStatus.FAILED:
        return "end"

    return "finalize"