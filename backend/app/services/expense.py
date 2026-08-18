from __future__ import annotations

from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import (
    ResourceNotFoundError,
    ValidationError,
)
from app.core.ids import generate_expense_id

from app.domain.models.expense import ExpenseModel
from app.domain.schemas.enums import ClaimStatus
from app.domain.schemas.expenses import (
    Expense,
    ExpenseCreate,
    ExpenseUpdate,
)

from app.repositories.claim import ClaimRepository
from app.repositories.expense import ExpenseRepository


class ExpenseService:
    """
    Business logic for claim expenses.

    Responsibilities:

    - Create expenses for draft claims
    - Retrieve expenses
    - Update expenses belonging to draft claims
    - Delete expenses belonging to draft claims
    - Maintain claim.total_requested_amount
    """

    def __init__(
        self,
        session: AsyncSession,
        repository: ExpenseRepository,
        claim_repository: ClaimRepository,
    ) -> None:
        self._session = session
        self._repository = repository
        self._claim_repository = claim_repository

    # ==============================================================
    # INTERNAL VALIDATION
    # ==============================================================

    @staticmethod
    def _validate_claim_is_draft(
        claim_status: str,
        claim_id: str,
    ) -> None:
        """
        Ensure the claim can still be modified.

        Expenses can only be changed while the claim is DRAFT.
        """

        if claim_status != ClaimStatus.DRAFT.value:
            raise ValidationError(
                "Expenses can only be modified while the claim "
                "is in DRAFT status.",
                details={
                    "claim_id": claim_id,
                    "current_status": claim_status,
                    "required_status": ClaimStatus.DRAFT.value,
                },
            )

    @staticmethod
    def _validate_amount(
        amount: Decimal,
    ) -> None:
        """
        Validate expense reimbursement amount.
        """

        if amount <= Decimal("0.00"):
            raise ValidationError(
                "Expense requested amount must be greater than zero.",
                details={
                    "requested_amount": str(amount),
                },
            )

    @staticmethod
    def _validate_description(
        description: str,
    ) -> str:
        """
        Normalize and validate expense description.
        """

        value = description.strip()

        if not value:
            raise ValidationError(
                "Expense description cannot be empty."
            )

        return value

    # ==============================================================
    # INTERNAL CLAIM LOOKUP
    # ==============================================================

    async def _get_claim_for_modification(
        self,
        claim_id: str,
    ):
        """
        Retrieve a claim and verify that it can be modified.
        """

        claim_id = claim_id.strip()

        if not claim_id:
            raise ValidationError(
                "Claim ID is required.",
                details={
                    "field": "claim_id",
                },
            )

        claim = await self._claim_repository.get_by_id(
            claim_id,
        )

        if claim is None:
            raise ResourceNotFoundError(
                resource="Claim",
                identifier=claim_id,
            )

        self._validate_claim_is_draft(
            claim.status,
            claim_id,
        )

        return claim

    # ==============================================================
    # RECALCULATE CLAIM TOTAL
    # ==============================================================

    async def _recalculate_claim_total(
        self,
        claim,
    ) -> Decimal:
        """
        Recalculate the claim total from persisted expenses.

        The database value is always derived from the expenses,
        rather than incrementally trusting the caller.

        This prevents stale totals after create/update/delete.
        """

        expenses = await self._repository.get_by_claim_id(
            claim.id,
        )

        total = sum(
            (
                expense.requested_amount
                for expense in expenses
            ),
            Decimal("0.00"),
        )

        claim.total_requested_amount = total

        await self._claim_repository.update(
            claim,
        )

        return total

    # ==============================================================
    # CREATE
    # ==============================================================

    async def create(
        self,
        claim_id: str,
        expense: ExpenseCreate,
    ) -> Expense:
        """
        Create an expense under a draft claim.

        The backend generates:

        - expense ID
        - claim ID relationship
        - receipt_id = NULL
        - receipt_valid = False
        """

        # ----------------------------------------------------------
        # 1. Validate claim
        # ----------------------------------------------------------

        claim = await self._get_claim_for_modification(
            claim_id,
        )

        # ----------------------------------------------------------
        # 2. Validate amount
        # ----------------------------------------------------------

        self._validate_amount(
            expense.requested_amount,
        )

        # ----------------------------------------------------------
        # 3. Validate description
        # ----------------------------------------------------------

        description = self._validate_description(
            expense.description,
        )

        # ----------------------------------------------------------
        # 4. Generate expense ID
        # ----------------------------------------------------------

        expense_id = generate_expense_id()

        # ----------------------------------------------------------
        # 5. Create Expense model
        # ----------------------------------------------------------

        expense_model = ExpenseModel(
            id=expense_id,
            claim_id=claim.id,
            category=expense.category.value,
            requested_amount=expense.requested_amount,
            date=expense.date,
            description=description,

            # Receipt belongs to Phase 3.
            receipt_id=None,
            receipt_valid=False,
        )

        # ----------------------------------------------------------
        # 6. Persist expense
        # ----------------------------------------------------------

        await self._repository.create(
            expense_model,
        )

        # ----------------------------------------------------------
        # 7. Recalculate claim total
        # ----------------------------------------------------------

        await self._recalculate_claim_total(
            claim,
        )

        # ----------------------------------------------------------
        # 8. Reload expense
        # ----------------------------------------------------------

        created_expense = await self._repository.get_by_id(
            expense_id,
        )

        if created_expense is None:
            raise ResourceNotFoundError(
                resource="Expense",
                identifier=expense_id,
            )

        return Expense.model_validate(
            created_expense,
        )

    # ==============================================================
    # GET BY ID
    # ==============================================================

    async def get_by_id(
        self,
        claim_id: str,
        expense_id: str,
    ) -> Expense:
        """
        Retrieve an expense belonging to a specific claim.
        """

        claim_id = claim_id.strip()
        expense_id = expense_id.strip()

        if not claim_id:
            raise ValidationError(
                "Claim ID is required.",
            )

        if not expense_id:
            raise ValidationError(
                "Expense ID is required.",
            )

        expense = await self._repository.get_by_id_and_claim_id(
            expense_id=expense_id,
            claim_id=claim_id,
        )

        if expense is None:
            raise ResourceNotFoundError(
                resource="Expense",
                identifier=expense_id,
            )

        return Expense.model_validate(
            expense,
        )

    # ==============================================================
    # GET BY CLAIM
    # ==============================================================

    async def get_by_claim_id(
        self,
        claim_id: str,
        *,
        offset: int = 0,
        limit: int = 100,
    ) -> list[Expense]:
        """
        Retrieve expenses belonging to a claim.
        """

        claim_id = claim_id.strip()

        if not claim_id:
            raise ValidationError(
                "Claim ID is required.",
            )

        # Verify parent claim exists.
        claim = await self._claim_repository.get_by_id(
            claim_id,
        )

        if claim is None:
            raise ResourceNotFoundError(
                resource="Claim",
                identifier=claim_id,
            )

        expenses = await self._repository.get_by_claim_id(
            claim_id=claim_id,
            offset=offset,
            limit=limit,
        )

        return [
            Expense.model_validate(expense)
            for expense in expenses
        ]

    # ==============================================================
    # UPDATE
    # ==============================================================

    async def update(
        self,
        claim_id: str,
        expense_id: str,
        expense: ExpenseUpdate,
    ) -> Expense:
        """
        Update an expense belonging to a draft claim.

        Only employee-editable fields can be modified.
        Receipt information is managed separately in Phase 3.
        """

        # ----------------------------------------------------------
        # 1. Validate parent claim
        # ----------------------------------------------------------

        claim = await self._get_claim_for_modification(
            claim_id,
        )

        # ----------------------------------------------------------
        # 2. Find expense inside claim
        # ----------------------------------------------------------

        expense_model = (
            await self._repository.get_by_id_and_claim_id(
                expense_id=expense_id,
                claim_id=claim.id,
            )
        )

        if expense_model is None:
            raise ResourceNotFoundError(
                resource="Expense",
                identifier=expense_id,
            )

        # ----------------------------------------------------------
        # 3. Apply partial update
        # ----------------------------------------------------------

        update_data = expense.model_dump(
            exclude_unset=True,
        )

        if not update_data:
            raise ValidationError(
                "At least one expense field must be provided "
                "for update.",
            )

        if "category" in update_data:
            expense_model.category = (
                update_data["category"].value
            )

        if "requested_amount" in update_data:

            amount = update_data[
                "requested_amount"
            ]

            self._validate_amount(
                amount,
            )

            expense_model.requested_amount = amount

        if "date" in update_data:
            expense_model.date = update_data["date"]

        if "description" in update_data:

            expense_model.description = (
                self._validate_description(
                    update_data["description"],
                )
            )

        # ----------------------------------------------------------
        # IMPORTANT
        # ----------------------------------------------------------
        # receipt_id and receipt_valid are intentionally NOT
        # accepted from ExpenseUpdate.
        #
        # Receipt changes belong to Phase 3.
        # ----------------------------------------------------------

        # ----------------------------------------------------------
        # 4. Persist expense
        # ----------------------------------------------------------

        await self._repository.update(
            expense_model,
        )

        # ----------------------------------------------------------
        # 5. Recalculate claim total
        # ----------------------------------------------------------

        await self._recalculate_claim_total(
            claim,
        )

        # ----------------------------------------------------------
        # 6. Reload expense
        # ----------------------------------------------------------

        updated_expense = (
            await self._repository.get_by_id_and_claim_id(
                expense_id=expense_id,
                claim_id=claim.id,
            )
        )

        if updated_expense is None:
            raise ResourceNotFoundError(
                resource="Expense",
                identifier=expense_id,
            )

        return Expense.model_validate(
            updated_expense,
        )

    # ==============================================================
    # DELETE
    # ==============================================================

    async def delete(
        self,
        claim_id: str,
        expense_id: str,
    ) -> None:
        """
        Delete an expense from a draft claim.

        Claim total is recalculated after deletion.
        """

        # ----------------------------------------------------------
        # 1. Validate parent claim
        # ----------------------------------------------------------

        claim = await self._get_claim_for_modification(
            claim_id,
        )

        # ----------------------------------------------------------
        # 2. Find expense
        # ----------------------------------------------------------

        expense = (
            await self._repository.get_by_id_and_claim_id(
                expense_id=expense_id,
                claim_id=claim.id,
            )
        )

        if expense is None:
            raise ResourceNotFoundError(
                resource="Expense",
                identifier=expense_id,
            )

        # ----------------------------------------------------------
        # 3. Delete
        # ----------------------------------------------------------

        await self._repository.delete(
            expense,
        )

        # ----------------------------------------------------------
        # 4. Recalculate claim total
        # ----------------------------------------------------------

        await self._recalculate_claim_total(
            claim,
        )