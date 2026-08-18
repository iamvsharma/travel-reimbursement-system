from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import (
    ResourceAlreadyExistsError,
    ResourceNotFoundError,
    ValidationError,
)
from app.core.ids import generate_claim_id
from app.domain.models.claim import ClaimModel
from app.domain.schemas.claim import (
    Claim,
    ClaimCreate,
    ClaimUpdate,
)
from app.domain.schemas.enums import ClaimStatus
from app.repositories.claim import ClaimRepository
from app.repositories.employee import EmployeeRepository


class ClaimService:
    """
    Business logic for reimbursement claims.

    Phase 1 is responsible for Draft Claim lifecycle only.

    Expenses are handled by ExpenseService in Phase 2.
    Receipts are handled by ReceiptService in Phase 3.
    Submission is handled in a later phase.
    """

    def __init__(
        self,
        session: AsyncSession,
        repository: ClaimRepository | None = None,
        employee_repository: EmployeeRepository | None = None,
    ) -> None:

        self._session = session
        self._repository = (repository or ClaimRepository(session))

        self._employee_repository = (
            employee_repository
            or EmployeeRepository(session)
        )

    # ==============================================================
    # CREATE
    # ==============================================================

    async def create(self,claim: ClaimCreate) -> Claim:
        """
        Create a new Draft claim.

        The backend generates:

        - claim ID
        - status
        - created_at
        - total_requested_amount

        Expenses are added separately.
        """

        # ----------------------------------------------------------
        # 1. Validate employee
        # ----------------------------------------------------------

        employee_id = claim.employee_id.strip()

        employee = await self._employee_repository.get_by_id(employee_id)

        if employee is None:
            raise ResourceNotFoundError(resource="Employee",identifier=employee_id)

        # ----------------------------------------------------------
        # 2. Generate claim ID
        # ----------------------------------------------------------

        claim_id = generate_claim_id()

        # ----------------------------------------------------------
        # 3. Create model
        # ----------------------------------------------------------

        claim_model = ClaimModel(
            id=claim_id,
            employee_id=employee_id,
            purpose=claim.purpose.strip(),
            status=ClaimStatus.DRAFT.value,
            total_requested_amount=0,
        )

        # ----------------------------------------------------------
        # 4. Persist
        # ----------------------------------------------------------

        await self._repository.create(claim_model)

        # ----------------------------------------------------------
        # 5. Reload aggregate
        # ----------------------------------------------------------

        created_claim = await self._repository.get_by_id(claim_id,)

        if created_claim is None:
            raise ResourceNotFoundError(resource="Claim",identifier=claim_id)

        return Claim.model_validate(
            created_claim,
        )

    # ==============================================================
    # GET BY ID
    # ==============================================================

    async def get_by_id(self,claim_id: str) -> Claim:
        """
        Retrieve a claim by ID.
        """

        claim_id = claim_id.strip()

        if not claim_id:
            raise ValidationError(
                "Claim ID is required.",
                details={
                    "field": "claim_id",
                },
            )

        claim_model = await self._repository.get_by_id( claim_id,)

        if claim_model is None:
            raise ResourceNotFoundError( resource="Claim",identifier=claim_id,)

        return Claim.model_validate(claim_model)

    # ==============================================================
    # GET ALL
    # ==============================================================

    async def get_all( self, *, offset: int = 0, limit: int = 100) -> list[Claim]:
        """
        Retrieve claims using offset-based pagination.
        """

        claims = await self._repository.get_all(
            offset=offset,
            limit=limit,
        )

        return [
            Claim.model_validate(claim)
            for claim in claims
        ]

    # ==============================================================
    # UPDATE
    # ==============================================================

    async def update(self,claim_id: str,claim: ClaimUpdate) -> Claim:
        """
        Update a Draft claim.

        Only Draft claims can be modified in Phase 1.
        """
        claim_id = claim_id.strip()
        if not claim_id:
            raise ValidationError(
                "Claim ID is required.",
                details={
                    "field": "claim_id",
                },
            )

        claim_model = await self._repository.get_by_id(claim_id)

        if claim_model is None:
            raise ResourceNotFoundError(resource="Claim",identifier=claim_id)

        # ----------------------------------------------------------
        # Only DRAFT claims can be modified
        # ----------------------------------------------------------

        if claim_model.status != ClaimStatus.DRAFT.value:
            raise ValidationError(
                "Only draft claims can be updated.",
                details={
                    "claim_id": claim_id,
                    "current_status": claim_model.status,
                    "required_status": ClaimStatus.DRAFT.value,
                },
            )

        # ----------------------------------------------------------
        # Partial update
        # ----------------------------------------------------------

        update_data = claim.model_dump(exclude_unset=True)

        if "purpose" in update_data:
            claim_model.purpose = update_data["purpose"].strip()

        # ----------------------------------------------------------
        # Persist
        # ----------------------------------------------------------

        updated_claim = await self._repository.update(claim_model)

        # ----------------------------------------------------------
        # Reload
        # ----------------------------------------------------------

        result = await self._repository.get_by_id(claim_id)

        if result is None:
            raise ResourceNotFoundError(resource="Claim",identifier=claim_id)

        return Claim.model_validate(result)

    # ==============================================================
    # DELETE
    # ==============================================================

    async def delete(self, claim_id: str) -> None:
        """
        Delete a Draft claim.
        Only Draft claims can be deleted.
        """
        claim_id = claim_id.strip()
        if not claim_id:
            raise ValidationError("Claim ID is required.", details={"field": "claim_id"})

        claim_model = await self._repository.get_by_id(claim_id)

        if claim_model is None:
            raise ResourceNotFoundError(resource="Claim",identifier=claim_id)

        # ----------------------------------------------------------
        # Only DRAFT claims can be deleted
        # ----------------------------------------------------------

        if claim_model.status != ClaimStatus.DRAFT.value:
            raise ValidationError(
                "Only draft claims can be deleted.",
                details={
                    "claim_id": claim_id,
                    "current_status": claim_model.status,
                    "required_status": ClaimStatus.DRAFT.value,
                }
            )

        await self._repository.delete( claim_model)