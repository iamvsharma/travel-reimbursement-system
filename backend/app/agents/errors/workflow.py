from __future__ import annotations


class WorkflowError(Exception):
    """
    Base exception for workflow-related failures.
    """

    def __init__( self, message: str, *, retryable: bool = False) -> None:
        super().__init__(message)

        self.message = message
        self.retryable = retryable


class BusinessError(WorkflowError):
    """
    Error caused by invalid business state.

    These errors should NOT be retried.
    """

    def __init__(self, message: str) -> None:
        super().__init__(
            message,
            retryable=False,
        )


class ClaimNotFoundError(BusinessError):
    def __init__(
        self,
        claim_id: str,
    ) -> None:
        super().__init__(
            f"Claim not found: {claim_id}"
        )


class EmployeeNotFoundError(BusinessError):
    def __init__(
        self,
        employee_id: str,
    ) -> None:
        super().__init__(
            f"Employee not found: {employee_id}"
        )


class InfrastructureError(WorkflowError):
    """
    Error caused by an infrastructure dependency.

    These errors may be retryable.
    """

    def __init__(
        self,
        message: str,
        *,
        retryable: bool = True,
    ) -> None:
        super().__init__(
            message,
            retryable=retryable,
        )


class RepositoryError(InfrastructureError):
    pass