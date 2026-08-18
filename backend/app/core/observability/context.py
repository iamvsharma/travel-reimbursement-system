from __future__ import annotations

from contextvars import ContextVar
from typing import Optional


request_id_context: ContextVar[Optional[str]] = ContextVar("request_id",default=None)
trace_id_context: ContextVar[Optional[str]] = ContextVar("trace_id", default=None)
workflow_id_context: ContextVar[Optional[str]] = ContextVar("workflow_id", default=None)
claim_id_context: ContextVar[Optional[str]] = ContextVar("claim_id", default=None)


def get_request_id() -> str | None:
    """Return the current request ID."""
    return request_id_context.get()


def get_trace_id() -> str | None:
    """Return the current trace ID."""
    return trace_id_context.get()

def get_workflow_id() -> str | None:
    return workflow_id_context.get()


def get_claim_id() -> str | None:
    return claim_id_context.get()


def set_request_id(request_id: str) -> None:
    """Set the current request ID."""
    request_id_context.set(request_id)


def set_trace_id(trace_id: str) -> None:
    """Set the current trace ID."""
    trace_id_context.set(trace_id)


def set_workflow_id(workflow_id: str) -> None:
    workflow_id_context.set(workflow_id)


def set_claim_id(claim_id: str) -> None:
    claim_id_context.set(claim_id)
    
    
def set_workflow_id(workflow_id: str) -> None:
    workflow_id_context.set(workflow_id)


def set_claim_id(claim_id: str) -> None:
    claim_id_context.set(claim_id)


def clear_context() -> None:
    """Clear request-scoped observability context."""
    request_id_context.set(None)
    trace_id_context.set(None)
    workflow_id_context.set(None)
    claim_id_context.set(None)