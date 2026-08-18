from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Response, status, HTTPException

from app.api.dependencies import get_claim_service
from app.domain.schemas.claim import Claim, ClaimCreate, ClaimUpdate
from app.services.claim import ClaimService

from app.application.usecases.process_claim import ProcessClaimUseCase
from app.api.dependencies import get_process_claim_use_case
from app.agents.state.status import WorkflowStatus


router = APIRouter(
    prefix="/claims",
    tags=["Claims"],
)


# ==============================================================
# CREATE
# ==============================================================

@router.post(
    "",
    response_model=Claim,
    status_code=status.HTTP_201_CREATED,
    summary="Create draft claim",
    description="Create a new reimbursement claim in DRAFT state.",
)
async def create_claim(claim: ClaimCreate,service: ClaimService = Depends(get_claim_service,)) -> Claim:

    return await service.create(claim,)


# ==============================================================
# GET ALL
# ==============================================================

@router.get(
    "",
    response_model=list[Claim],
    status_code=status.HTTP_200_OK,
    summary="List claims",
    description="Return a paginated list of reimbursement claims.",
)
async def list_claims(
    offset: int = Query(
        default=0,
        ge=0,
        description="Number of claims to skip.",
    ),
    limit: int = Query(
        default=100,
        ge=1,
        le=500,
        description="Maximum number of claims to return.",
    ),
    service: ClaimService = Depends(
        get_claim_service,
    ),
) -> list[Claim]:

    return await service.get_all( offset=offset, limit=limit)


# ==============================================================
# GET BY ID
# ==============================================================

@router.get(
    "/{claim_id}",
    response_model=Claim,
    status_code=status.HTTP_200_OK,
    summary="Get claim",
    description="Return a reimbursement claim by ID.",
)
async def get_claim(claim_id: str,service: ClaimService = Depends(get_claim_service,)) -> Claim:

    return await service.get_by_id( claim_id)


# ==============================================================
# UPDATE
# ==============================================================

@router.patch(
    "/{claim_id}",
    response_model=Claim,
    status_code=status.HTTP_200_OK,
    summary="Update draft claim",
    description="Update an existing draft claim.",
)
async def update_claim( claim_id: str,claim: ClaimUpdate,service: ClaimService = Depends(get_claim_service)) -> Claim:

    return await service.update(claim_id,claim)


# ==============================================================
# DELETE
# ==============================================================

@router.delete(
    "/{claim_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete draft claim",
    description="Delete an existing draft claim.",
)
async def delete_claim(claim_id: str,service: ClaimService = Depends(get_claim_service)) -> Response:

    await service.delete(
        claim_id,
    )

    return Response(
        status_code=status.HTTP_204_NO_CONTENT,
    )
    

@router.post("/{claim_id}/process")
async def process_claim(claim_id: str, use_case: ProcessClaimUseCase = Depends(get_process_claim_use_case)):
    result = await use_case.execute(claim_id=claim_id, requested_by="current_user")
    print(result)
    status = result.get("status")
    if status == WorkflowStatus.FAILED:
        print(status)
        raise HTTPException(
            status_code=404,
            detail={
                "code": "CLAIM_PROCESSING_FAILED",
                "workflow_id": result["workflow_id"],
                "claim_id": claim_id,
                "errors": result["errors"],
            },
        )
    return result
