from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from pydantic import Field, field_validator

from app.domain.schemas.base import DomainSchema
from app.domain.schemas.enums import ClaimStatus
from app.domain.schemas.expenses import Expense


class ClaimBase(DomainSchema):
    """
    Common fields shared by claim operations.
    """

    purpose: str = Field(...,min_length=1,max_length=255,description="Purpose of the business travel.",)

    @field_validator("purpose")
    @classmethod
    def validate_purpose(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError(
                "Purpose cannot be empty."
            )

        return value


class ClaimCreate(ClaimBase):
    """
    Create a new draft claim.

    Claim ID, status, timestamps and total amount
    are controlled by the backend.

    Expenses are added separately in Phase 2.
    """

    employee_id: str = Field( ..., min_length=1, max_length=50,description="Employee submitting the claim.")

    @field_validator("employee_id")
    @classmethod
    def validate_employee_id(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError(
                "Employee ID cannot be empty."
            )

        return value


class ClaimUpdate(DomainSchema):
    """
    Update a draft claim.

    Only editable claim fields are exposed.

    Workflow-controlled fields such as status,
    submitted_at and total_requested_amount cannot
    be modified through this schema.
    """

    purpose: str | None = Field( default=None, min_length=1,max_length=255,description="Updated purpose of the business travel.",)

    @field_validator("purpose")
    @classmethod
    def validate_purpose(cls, value: str | None) -> str | None:
        if value is None:
            return None

        value = value.strip()

        if not value:
            raise ValueError(
                "Purpose cannot be empty."
            )

        return value


class Claim(DomainSchema):
    """
    Persisted claim representation.
    """

    id: str = Field(...,min_length=1, max_length=50,)
    employee_id: str = Field( ...,min_length=1,max_length=50)
    purpose: str = Field( ..., min_length=1, max_length=255)
    created_at: datetime
    submitted_at: datetime | None = None
    status: ClaimStatus = ClaimStatus.DRAFT
    total_requested_amount: Decimal = Field(...,ge=Decimal("0.00"),max_digits=14,decimal_places=2)
    expenses: list[Expense] = Field(
        default_factory=list,
        description="Expenses belonging to this claim.",
    )