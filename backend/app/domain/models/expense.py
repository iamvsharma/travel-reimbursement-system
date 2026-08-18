from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    Date,
    ForeignKey,
    Numeric,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.domain.models.base import Base

if TYPE_CHECKING:
    from app.domain.models.claim import ClaimModel
    from app.domain.models.receipt import ReceiptModel


class ExpenseModel(Base):
    """
    Database model representing an individual expense
    belonging to a reimbursement claim.

    An expense:
        - belongs to exactly one claim
        - can have zero or more receipts
        - is deleted when its parent claim is deleted
    """

    __tablename__ = "expenses"

    # ================================================================
    # IDENTITY
    # ================================================================

    id: Mapped[str] = mapped_column(
        String(50),
        primary_key=True,
    )

    # ================================================================
    # CLAIM
    # ================================================================

    claim_id: Mapped[str] = mapped_column(
        ForeignKey(
            "claims.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    # ================================================================
    # EXPENSE INFORMATION
    # ================================================================

    category: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    requested_amount: Mapped[Decimal] = mapped_column(
        Numeric(14, 2),
        nullable=False,
    )

    date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )

    description: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    # ================================================================
    # RECEIPTS
    # ================================================================

    # NOTE:
    # There is intentionally NO receipt_id column here.
    #
    # ReceiptModel owns the foreign key:
    #
    #     receipts.expense_id -> expenses.id
    #
    # This allows one expense to have multiple receipts.

    # ================================================================
    # RELATIONSHIPS
    # ================================================================

    claim: Mapped["ClaimModel"] = relationship(
        "ClaimModel",
        back_populates="expenses",
    )

    receipts: Mapped[list["ReceiptModel"]] = relationship(
        "ReceiptModel",
        back_populates="expense",
        cascade="all, delete-orphan",
        passive_deletes=True,
        foreign_keys="ReceiptModel.expense_id",
    )