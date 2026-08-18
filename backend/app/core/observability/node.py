from __future__ import annotations

from time import perf_counter
from typing import Any, Awaitable, Callable

from opentelemetry import trace

from app.core.observability.metrics import REIMBURSEMENT_NODE_DURATION_SECONDS, REIMBURSEMENT_NODE_ERRORS_TOTAL, REIMBURSEMENT_NODE_EXECUTIONS_TOTAL


tracer = trace.get_tracer("travel-reimbursement.nodes")


class ObservedNode:
    def __init__(self, *, name: str, handler: Callable[..., Awaitable[dict[str, Any]]]) -> None:
        self.name = name
        self.handler = handler

    async def __call__(self, state) -> dict[str, Any]:
        started_at = perf_counter()
        workflow_id = state.get("workflow_id")
        claim_id = state.get("claim_id")

        with tracer.start_as_current_span(f"workflow.node.{self.name}") as span:
            span.set_attribute("workflow.node",self.name)

            if workflow_id:
                span.set_attribute("workflow.id",workflow_id)

            if claim_id:
                span.set_attribute("claim.id",claim_id)

            try:
                result = await self.handler(state)

                duration = perf_counter() - started_at

                REIMBURSEMENT_NODE_EXECUTIONS_TOTAL.labels(node=self.name, status="success").inc()
                REIMBURSEMENT_NODE_DURATION_SECONDS.labels(node=self.name).observe(duration)

                span.set_attribute("workflow.node.status","success")

                return result

            except Exception as exc:

                duration = perf_counter() - started_at
                REIMBURSEMENT_NODE_EXECUTIONS_TOTAL.labels(node=self.name, status="error").inc()
                REIMBURSEMENT_NODE_ERRORS_TOTAL.labels(node=self.name, error_type=type(exc).__name__,).inc()
                REIMBURSEMENT_NODE_DURATION_SECONDS.labels(node=self.name).observe(duration)

                span.set_attribute("workflow.node.status","error")
                span.record_exception(exc)

                raise