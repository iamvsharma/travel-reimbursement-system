from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Numeric,
    String,
    func,
)
from sqlalchemy.orm import (
    Mapped,
    mapped_column,
    relationship,
)

from app.domain.models.base import Base

if TYPE_CHECKING:
    from app.domain.models.employee import EmployeeModel
    from app.domain.models.expense import ExpenseModel
    from app.domain.models.decision import DecisionModel
    from app.domain.models.human_review import HumanReviewModel


class ClaimModel(Base):
    """
    Database model representing a reimbursement claim.
    """

    __tablename__ = "claims"

    # ==============================================================
    # PRIMARY KEY
    # ==============================================================

    id: Mapped[str] = mapped_column(
        String(50),
        primary_key=True,
    )

    # ==============================================================
    # EMPLOYEE
    # ==============================================================

    employee_id: Mapped[str] = mapped_column(
        ForeignKey(
            "employees.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    employee: Mapped["EmployeeModel"] = relationship(
        "EmployeeModel",
        back_populates="claims",
    )

    # ==============================================================
    # CLAIM DATA
    # ==============================================================

    purpose: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    # ==============================================================
    # TIMESTAMPS
    # ==============================================================

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    submitted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # ==============================================================
    # STATUS
    # ==============================================================

    status: Mapped[str] = mapped_column(String(50),nullable=False,default="DRAFT",server_default="DRAFT",index=True)

    # ==============================================================
    # AMOUNT
    # ==============================================================
    total_requested_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2),nullable=False,default=Decimal("0.00"),server_default="0")

    # ==============================================================
    # RELATIONSHIPS
    # ==============================================================
    expenses: Mapped[list["ExpenseModel"]] = relationship("ExpenseModel",back_populates="claim",cascade="all, delete-orphan",)
    decision: Mapped["DecisionModel | None"] = relationship("DecisionModel",back_populates="claim",uselist=False,cascade="all, delete-orphan",)
    human_reviews: Mapped[list["HumanReviewModel"]] = relationship("HumanReviewModel",back_populates="claim",cascade="all, delete-orphan",)