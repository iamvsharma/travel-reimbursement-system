from __future__ import annotations

from sqlalchemy.exc import DBAPIError, OperationalError

from langgraph.errors import NodeTimeoutError
from langgraph.types import RetryPolicy


RETRYABLE_EXCEPTIONS = (
    OperationalError,
    DBAPIError,
    NodeTimeoutError,
)


def reimbursement_retry_policy() -> RetryPolicy:
    return RetryPolicy(
        max_attempts=3,
        initial_interval=1.0,
        backoff_factor=2.0,
        max_interval=10.0,
        jitter=True,
        retry_on=RETRYABLE_EXCEPTIONS,
    )