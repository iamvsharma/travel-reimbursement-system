from __future__ import annotations
from time import perf_counter
from uuid import uuid4
from opentelemetry import trace
from app.agents.state.reimbursement import TravelReimbursementState
from app.agents.state.status import WorkflowStatus
from app.core.observability.correlation import set_trace_context
from app.core.observability.metrics import REIMBURSEMENT_WORKFLOW_DURATION_SECONDS, REIMBURSEMENT_WORKFLOWS_TOTAL

tracer = trace.get_tracer(
    "travel-reimbursement.workflow"
)


class ProcessClaimUseCase:
    def __init__(self, reimbursement_graph) -> None:
        self.reimbursement_graph = (reimbursement_graph)

    async def execute( self, *, claim_id: str, requested_by: str ) -> dict:
        workflow_id = str(uuid4())
        with tracer.start_as_current_span("reimbursement.workflow") as span:
            span.set_attribute("workflow.id",workflow_id)
            span.set_attribute("claim.id",claim_id)
            span.set_attribute("workflow.type", "travel_reimbursement")
            set_trace_context(workflow_id=workflow_id,claim_id=claim_id)
            
            initial_state: TravelReimbursementState = {
                "workflow_id": workflow_id,
                "claim_id": claim_id,
                "status": WorkflowStatus.CREATED,
                "completed_nodes": [],
                "errors": [],
                "human_review_required": False,
                "human_review_reason": None,
            }
        
            config = {
                "configurable": {
                    "thread_id": workflow_id
                }
            }
            
            started_at = perf_counter()
            
            try:
            

                result = await self.reimbursement_graph.ainvoke(initial_state, config=config)
                status = result["status"]
                
                if status is not None:

                    span.set_attribute(
                        "workflow.status",
                        status.value
                        if hasattr(status, "value")
                        else str(status),
                    )

                REIMBURSEMENT_WORKFLOWS_TOTAL.labels(status=status.value).inc()
                return result
            
            finally:
                
                duration = perf_counter() - started_at
                REIMBURSEMENT_WORKFLOW_DURATION_SECONDS.observe(duration)
            