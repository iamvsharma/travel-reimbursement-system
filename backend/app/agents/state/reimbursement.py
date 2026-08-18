from __future__ import annotations

from decimal import Decimal
from typing import TypedDict

from app.domain.schemas.claim import Claim
from app.domain.schemas.employee import Employee
from app.domain.schemas.expenses import Expense
from app.domain.schemas.receipt import Receipt
from app.agents.state.errors import WorkflowErrorInfo


class TravelReimbursementState(TypedDict, total=False):
    """
    Shared state for the travel reimbursement LangGraph workflow.
    This state represents workflow context, not database persistence.
    """
    workflow_id: str
    # ------------------------------------------------------------------
    # Request identity
    # ------------------------------------------------------------------

    claim_id: str
    employee_id: str

    # ------------------------------------------------------------------
    # Domain data
    # ------------------------------------------------------------------

    employee: Employee
    claim: Claim
    expenses: list[Expense]
    receipts: list[Receipt]

    # ------------------------------------------------------------------
    # Workflow lifecycle
    # ------------------------------------------------------------------

    status: str
    current_node: str
    completed_nodes: list[str]

    # ------------------------------------------------------------------
    # Errors
    # ------------------------------------------------------------------

    errors: list[WorkflowErrorInfo]

    # ------------------------------------------------------------------
    # Future agent results
    # ------------------------------------------------------------------

    receipt_validation_result: object | None
    policy_evaluation_result: object | None
    duplicate_detection_result: object | None
    fraud_detection_result: object | None
    calculation_result: object | None
    approval_decision: object | None

    # ------------------------------------------------------------------
    # Human review
    # ------------------------------------------------------------------

    human_review_required: bool
    human_review_reason: str | None

    # ------------------------------------------------------------------
    # Final calculation
    # ------------------------------------------------------------------

    total_requested_amount: Decimal | None
    total_approved_amount: Decimal | None