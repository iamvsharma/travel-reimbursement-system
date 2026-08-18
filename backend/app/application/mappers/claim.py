from app.domain.models.claim import ClaimModel
from app.domain.schemas.claim import Claim


def claim_model_to_schema(
    model: ClaimModel,
) -> Claim:
    """
    Convert SQLAlchemy ClaimModel into the
    Pydantic domain Claim schema.
    """

    return Claim.model_validate(
        model,
        from_attributes=True,
    )