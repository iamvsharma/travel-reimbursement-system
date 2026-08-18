from __future__ import annotations

from typing import Any, Dict, List, Optional, TYPE_CHECKING

from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, String, JSON, Numeric
from decimal import Decimal
from app.domain.models.base import Base
if TYPE_CHECKING:
    from app.domain.models.claim import ClaimModel

class DecisionModel(Base):
    __tablename__ = "decisions"

    claim_id: Mapped[str] = mapped_column(ForeignKey("claims.id"), primary_key=True)
    decision: Mapped[str] = mapped_column(String(50), nullable=False)  # DecisionType enum value
    requested_amount: Mapped[Decimal] = mapped_column(Numeric(14,2), nullable=False)
    approved_amount: Mapped[Decimal] = mapped_column(Numeric(14,2), nullable=False)
    rejected_amount: Mapped[Decimal] = mapped_column(Numeric(14,2), nullable=False)
    reason: Mapped[str] = mapped_column(String, nullable=False)
    policy_evidence: Mapped[Optional[List[Dict[str, Any]]]] = mapped_column(JSON, nullable=True)
    receipt_evidence: Mapped[Optional[List[str]]] = mapped_column(JSON, nullable=True)
    validation_results: Mapped[Optional[List[Dict[str, Any]]]] = mapped_column(JSON, nullable=True)
    confidence: Mapped[str] = mapped_column(String(20), nullable=False)  # ConfidenceLevel enum value
    manual_review_status: Mapped[bool] = mapped_column(Boolean, default=False)
    audit_references: Mapped[Optional[List[str]]] = mapped_column(JSON, nullable=True)

    # Relationships
    claim: Mapped["ClaimModel"] = relationship(back_populates="decision")
