from __future__ import annotations

from pydantic import Field, model_validator
from decimal import Decimal

from app.domain.schemas.base import DomainSchema
from app.domain.schemas.enums import DecisionType, ConfidenceLevel
from app.domain.schemas.policy_evidence import PolicyEvidence
from app.domain.schemas.validation import ValidationResult

class Decision(DomainSchema):
    """
    Automated reimbursement decision.
    """

    claim_id: str = Field(...,min_length=1,max_length=50)

    decision: DecisionType

    requested_amount: Decimal = Field(...,ge=Decimal("0"),max_digits=14,decimal_places=2)

    approved_amount: Decimal = Field(...,ge=Decimal("0"),max_digits=14,decimal_places=2,)

    rejected_amount: Decimal = Field(
        ...,
        ge=Decimal("0"),
        max_digits=14,
        decimal_places=2,
    )

    reason: str = Field( ..., min_length=1,)

    policy_evidence: list[PolicyEvidence] = Field(default_factory=list,)

    receipt_evidence: list[str] = Field(default_factory=list,)

    validation_results: list[ValidationResult] = Field(default_factory=list,)

    confidence: ConfidenceLevel

    manual_review_status: bool = False

    audit_references: list[str] = Field(default_factory=list,)

    @model_validator(mode="after")
    def validate_amounts(self) -> "Decision":
        """
        Validate the financial consistency of the decision.
        """

        if (
            self.approved_amount
            + self.rejected_amount
            != self.requested_amount
        ):
            raise ValueError(
                "approved_amount + rejected_amount "
                "must equal requested_amount"
            )

        if self.decision == DecisionType.APPROVE:
            if self.approved_amount != self.requested_amount:
                raise ValueError(
                    "APPROVE decision must approve "
                    "the full requested amount"
                )

            if self.rejected_amount != Decimal("0"):
                raise ValueError(
                    "APPROVE decision cannot have "
                    "a rejected amount"
                )

        elif self.decision == DecisionType.REJECT:
            if self.approved_amount != Decimal("0"):
                raise ValueError(
                    "REJECT decision cannot have "
                    "an approved amount"
                )

            if self.rejected_amount != self.requested_amount:
                raise ValueError(
                    "REJECT decision must reject "
                    "the full requested amount"
                )

        elif self.decision == DecisionType.PARTIALLY_APPROVE:
            if (
                self.approved_amount <= Decimal("0")
                or self.rejected_amount <= Decimal("0")
            ):
                raise ValueError(
                    "PARTIALLY_APPROVE requires both "
                    "approved and rejected amounts"
                )

        elif self.decision == DecisionType.MANUAL_REVIEW:
            if not self.manual_review_status:
                raise ValueError(
                    "MANUAL_REVIEW decision requires "
                    "manual_review_status=True"
                )

        return self