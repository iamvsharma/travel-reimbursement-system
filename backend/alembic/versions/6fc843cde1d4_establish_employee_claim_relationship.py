"""establish employee claim relationship

Revision ID: 6fc843cde1d4
Revises: 60d10c99e408
Create Date: 2026-08-13 09:52:02.281421

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = "6fc843cde1d4"
down_revision: Union[str, Sequence[str], None] = "60d10c99e408"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """
    Upgrade database schema.
    """

    # ================================================================
    # CLAIMS
    # ================================================================

    op.add_column(
        "claims",
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )

    op.alter_column(
        "claims",
        "status",
        existing_type=sa.VARCHAR(length=50),
        server_default="DRAFT",
        existing_nullable=False,
    )

    op.alter_column(
        "claims",
        "submitted_at",
        existing_type=postgresql.TIMESTAMP(timezone=True),
        server_default=None,
        nullable=True,
    )

    # ------------------------------------------------
    # Claim indexes
    # ------------------------------------------------

    op.create_index(
        "ix_claims_employee_id",
        "claims",
        ["employee_id"],
        unique=False,
    )

    op.create_index(
        "ix_claims_status",
        "claims",
        ["status"],
        unique=False,
    )

    # ------------------------------------------------
    # Employee → Claim foreign key
    # ------------------------------------------------

    op.drop_constraint(
        "claims_employee_id_fkey",
        "claims",
        type_="foreignkey",
    )

    op.create_foreign_key(
        "fk_claims_employee_id_employees",
        "claims",
        "employees",
        ["employee_id"],
        ["id"],
        ondelete="RESTRICT",
    )

    # ================================================================
    # EXPENSES
    # ================================================================

    op.alter_column(
        "expenses",
        "receipt_valid",
        existing_type=sa.BOOLEAN(),
        server_default="false",
        existing_nullable=False,
    )

    # ------------------------------------------------
    # Expense indexes
    # ------------------------------------------------

    op.create_index(
        "ix_expenses_claim_id",
        "expenses",
        ["claim_id"],
        unique=False,
    )

    op.create_index(
        "ix_expenses_receipt_id",
        "expenses",
        ["receipt_id"],
        unique=False,
    )

    # ------------------------------------------------
    # Claim → Expense foreign key
    # ------------------------------------------------

    op.drop_constraint(
        "expenses_claim_id_fkey",
        "expenses",
        type_="foreignkey",
    )

    op.create_foreign_key(
        "fk_expenses_claim_id_claims",
        "expenses",
        "claims",
        ["claim_id"],
        ["id"],
        ondelete="CASCADE",
    )

    # ------------------------------------------------
    # Receipt → Expense foreign key
    # ------------------------------------------------

    op.drop_constraint(
        "expenses_receipt_id_fkey",
        "expenses",
        type_="foreignkey",
    )

    op.create_foreign_key(
        "fk_expenses_receipt_id_receipts",
        "expenses",
        "receipts",
        ["receipt_id"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    """
    Downgrade database schema.
    """

    # ================================================================
    # EXPENSES
    # ================================================================

    op.drop_constraint(
        "fk_expenses_receipt_id_receipts",
        "expenses",
        type_="foreignkey",
    )

    op.create_foreign_key(
        "expenses_receipt_id_fkey",
        "expenses",
        "receipts",
        ["receipt_id"],
        ["id"],
    )

    op.drop_constraint(
        "fk_expenses_claim_id_claims",
        "expenses",
        type_="foreignkey",
    )

    op.create_foreign_key(
        "expenses_claim_id_fkey",
        "expenses",
        "claims",
        ["claim_id"],
        ["id"],
    )

    op.drop_index(
        "ix_expenses_receipt_id",
        table_name="expenses",
    )

    op.drop_index(
        "ix_expenses_claim_id",
        table_name="expenses",
    )

    op.alter_column(
        "expenses",
        "receipt_valid",
        existing_type=sa.BOOLEAN(),
        server_default=None,
        existing_nullable=False,
    )

    # ================================================================
    # CLAIMS
    # ================================================================

    op.drop_constraint(
        "fk_claims_employee_id_employees",
        "claims",
        type_="foreignkey",
    )

    op.create_foreign_key(
        "claims_employee_id_fkey",
        "claims",
        "employees",
        ["employee_id"],
        ["id"],
    )

    op.drop_index(
        "ix_claims_status",
        table_name="claims",
    )

    op.drop_index(
        "ix_claims_employee_id",
        table_name="claims",
    )

    op.alter_column(
        "claims",
        "submitted_at",
        existing_type=postgresql.TIMESTAMP(timezone=True),
        server_default=sa.text("now()"),
        nullable=False,
    )

    op.alter_column(
        "claims",
        "status",
        existing_type=sa.VARCHAR(length=50),
        server_default=None,
        existing_nullable=False,
    )

    op.drop_column(
        "claims",
        "created_at",
    )