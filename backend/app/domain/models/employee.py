from __future__ import annotations
from typing import TYPE_CHECKING
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.domain.models.base import Base
if TYPE_CHECKING:
    from app.domain.models.claim import ClaimModel

class EmployeeModel(Base):
    """
    Corporate employee.
    
    Authentication and authorization will be added later.
    """

    __tablename__ = "employees"

    id: Mapped[str] = mapped_column(String(50),primary_key=True)
    name: Mapped[str] = mapped_column( String(100), nullable=False )
    grade: Mapped[str] = mapped_column( String(20), nullable=False )
    department: Mapped[str] = mapped_column(String(50),nullable=False,)
    claims: Mapped[list["ClaimModel"]] = relationship("ClaimModel",back_populates="employee", cascade="all, delete-orphan")