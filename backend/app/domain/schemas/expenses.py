from __future__ import annotations

from datetime import date as DateType
from decimal import Decimal

from pydantic import Field, field_validator

from app.domain.schemas.base import DomainSchema
from app.domain.schemas.enums import ExpenseCategory


class ExpenseBase(DomainSchema):
    """
    Common expense fields.

    These fields represent information supplied by the employee
    when creating or updating an expense.
    """

    category: ExpenseCategory = Field(...,description="Expense policy category.")

    requested_amount: Decimal = Field(
        ...,
        gt=Decimal("0.00"),
        max_digits=14,
        decimal_places=2,
        description="Amount requested for reimbursement."
    )

    date: DateType = Field(
        ...,
        description="Date on which the expense occurred.",
    )

    description: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="Description of the expense.",
    )

    @field_validator("description")
    @classmethod
    def validate_description(
        cls,
        value: str,
    ) -> str:
        value = value.strip()

        if not value:
            raise ValueError(
                "Expense description cannot be empty."
            )

        return value


class ExpenseCreate(ExpenseBase):
    """
    Create a new expense for a draft claim.

    The following values are controlled by the backend:

    - expense ID
    - claim ID
    - receipt ID
    - receipt validation status
    """

    pass


class ExpenseUpdate(DomainSchema):
    """
    Update an existing expense belonging to a draft claim.

    Only employee-editable expense fields are allowed.
    Receipt fields are managed by ReceiptService in Phase 3.
    """

    category: ExpenseCategory | None = Field(
        default=None,
        description="Updated expense policy category.",
    )

    requested_amount: Decimal | None = Field(
        default=None,
        gt=Decimal("0.00"),
        max_digits=14,
        decimal_places=2,
        description="Updated reimbursement amount.",
    )

    date: DateType | None = Field(
        default=None,
        description="Updated expense transaction date.",
    )

    description: str | None = Field(
        default=None,
        min_length=1,
        max_length=255,
        description="Updated expense description.",
    )

    @field_validator("description")
    @classmethod
    def validate_description(
        cls,
        value: str | None,
    ) -> str | None:
        if value is None:
            return None

        value = value.strip()

        if not value:
            raise ValueError(
                "Expense description cannot be empty."
            )

        return value


class Expense(DomainSchema):
    """
    Persisted expense representation returned by the API.

    Includes backend-managed fields such as identity,
    claim relationship and receipt state.
    """

    id: str = Field(
        ...,
        min_length=1,
        max_length=50,
        description="Unique expense identifier.",
    )

    claim_id: str = Field(
        ...,
        min_length=1,
        max_length=50,
        description="Parent claim identifier.",
    )

    category: ExpenseCategory

    requested_amount: Decimal = Field(
        ...,
        gt=Decimal("0.00"),
        max_digits=14,
        decimal_places=2,
    )

    date: DateType

    description: str = Field(
        ...,
        min_length=1,
        max_length=255,
    )

    receipt_id: str | None = Field(
        default=None,
        max_length=50,
        description="Associated receipt identifier.",
    )

    receipt_valid: bool = Field(
        default=False,
        description="Whether the receipt passed validation.",
    )