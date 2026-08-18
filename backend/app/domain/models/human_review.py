from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import DateTime, ForeignKey, String

from app.domain.models.base import Base
if TYPE_CHECKING:
    from app.domain.models.claim import ClaimModel

class HumanReviewModel(Base):
    __tablename__ = "human_reviews"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    claim_id: Mapped[str] = mapped_column(ForeignKey("claims.id"), nullable=False)
    reviewer_id: Mapped[str] = mapped_column(String(50), nullable=False)
    reviewer_name: Mapped[str] = mapped_column(String(100), nullable=False)
    decision_override: Mapped[str] = mapped_column(String(50), nullable=False)  # DecisionType enum value
    override_reason: Mapped[str] = mapped_column(String, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=datetime.utcnow)

    # Relationships
    claim: Mapped["ClaimModel"] = relationship(back_populates="human_reviews")
