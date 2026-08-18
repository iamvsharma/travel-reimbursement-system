from opentelemetry import trace

from app.core.observability.context import (
    set_claim_id,
    set_trace_id,
    set_workflow_id,
)


def set_trace_context(
    *,
    workflow_id: str,
    claim_id: str,
) -> None:

    set_workflow_id(workflow_id)
    set_claim_id(claim_id)

    span = trace.get_current_span()
    span_context = span.get_span_context()

    if span_context.is_valid:

        trace_id = format(
            span_context.trace_id,
            "032x",
        )

        set_trace_id(trace_id)