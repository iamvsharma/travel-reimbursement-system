from __future__ import annotations

from typing import Any


class AppException(Exception):
    """
    Base exception for application-level errors.
    """

    def __init__(self,message: str,*, code: str = "APPLICATION_ERROR",details: Any | None = None,) -> None:
        super().__init__(message)

        self.message = message
        self.code = code
        self.details = details


class ResourceNotFoundError(AppException):
    """
    Raised when a requested resource does not exist.
    """

    def __init__(
        self,
        resource: str,
        identifier: str,
    ) -> None:
        super().__init__(
            message=f"{resource} '{identifier}' not found",
            code="RESOURCE_NOT_FOUND",
            details={
                "resource": resource,
                "identifier": identifier,
            },
        )


class ResourceAlreadyExistsError(AppException):
    """
    Raised when attempting to create a resource that already exists.
    """

    def __init__(
        self,
        resource: str,
        identifier: str,
    ) -> None:
        super().__init__(
            message=f"{resource} '{identifier}' already exists",
            code="RESOURCE_ALREADY_EXISTS",
            details={
                "resource": resource,
                "identifier": identifier,
            },
        )
        
class ValidationError(AppException):
    """
    Raised when a request is structurally valid but
    violates a business validation rule.
    """

    code = "VALIDATION_ERROR"
    status_code = 422

    def __init__(
        self,
        message: str,
        *,
        details: dict | None = None,
    ) -> None:
        self.message = message
        self.details = details or {}

        super().__init__(message)