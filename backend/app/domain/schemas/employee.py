from  datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field
from app.domain.schemas.enums import EmployeeGrade, ClaimStatus

class EmployeeBase(BaseModel):
    name: str = Field(...,min_length=1,max_length=100,)
    grade: EmployeeGrade
    department: str = Field(...,min_length=1,max_length=50,)


class EmployeeCreate(EmployeeBase):
    id: str = Field(..., min_length=1,max_length=50,)


class EmployeeUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    grade: EmployeeGrade | None = None
    department: str | None = Field(default=None, min_length=1, max_length=50,)


class Employee(EmployeeBase):
    model_config = ConfigDict(from_attributes=True,)
    id: str
    
class EmployeeClaimSummary(BaseModel):
    """Lightweight claim representation inside an employee response."""

    model_config = ConfigDict(
        from_attributes=True,
    )

    id: str
    purpose: str
    created_at: datetime
    submitted_at: datetime | None = None
    status: ClaimStatus
    total_requested_amount: Decimal
    
class EmployeeResponse(BaseModel):
    """Employee representation returned by the API."""

    model_config = ConfigDict(
        from_attributes=True,
    )

    id: str
    name: str
    grade: EmployeeGrade
    department: str
    claims: list[EmployeeClaimSummary] = Field(default_factory=list,)