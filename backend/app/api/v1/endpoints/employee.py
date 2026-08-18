from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Response, status

from app.api.dependencies import get_employee_service
from app.domain.schemas.employee import (
    EmployeeCreate,
    EmployeeResponse,
    EmployeeUpdate,
)
from app.services.employee import EmployeeService


router = APIRouter(
    prefix="/employees",
    tags=["Employees"],
)


# =============================================================================
# CREATE
# =============================================================================

@router.post(
    "",
    response_model=EmployeeResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create employee",
    description="Create a new corporate employee.",
)
async def create_employee(
    employee: EmployeeCreate,
    service: EmployeeService = Depends(get_employee_service),
) -> EmployeeResponse:
    """
    Create a new employee.

    Raises:
        ResourceAlreadyExistsError:
            Handled by the global exception handler when the employee
            already exists.
    """

    return await service.create(employee)


# =============================================================================
# LIST
# =============================================================================

@router.get(
    "",
    response_model=list[EmployeeResponse],
    status_code=status.HTTP_200_OK,
    summary="List employees",
    description="Return a paginated list of employees.",
)
async def list_employees(
    offset: int = Query(
        default=0,
        ge=0,
        description="Number of employees to skip.",
    ),
    limit: int = Query(
        default=100,
        ge=1,
        le=500,
        description="Maximum number of employees to return.",
    ),
    service: EmployeeService = Depends(get_employee_service),
) -> list[EmployeeResponse]:
    """
    Return employees using offset-based pagination.
    """

    employees = await service.get_all(
        offset=offset,
        limit=limit,
    )

    return list(employees)


# =============================================================================
# GET BY ID
# =============================================================================

@router.get(
    "/{employee_id}",
    response_model=EmployeeResponse,
    status_code=status.HTTP_200_OK,
    summary="Get employee",
    description="Return an employee by unique employee ID.",
)
async def get_employee(
    employee_id: str,
    service: EmployeeService = Depends(get_employee_service),
) -> EmployeeResponse:
    """
    Return a single employee.

    ResourceNotFoundError is intentionally not caught here.
    The global FastAPI exception handler converts it into HTTP 404.
    """

    return await service.get_by_id(employee_id)


# =============================================================================
# UPDATE
# =============================================================================

@router.patch(
    "/{employee_id}",
    response_model=EmployeeResponse,
    status_code=status.HTTP_200_OK,
    summary="Update employee",
    description="Partially update an existing employee.",
)
async def update_employee(
    employee_id: str,
    employee: EmployeeUpdate,
    service: EmployeeService = Depends(get_employee_service),
) -> EmployeeResponse:
    """
    Partially update an employee.

    Only fields provided in the request are modified.

    ResourceNotFoundError is handled globally.
    """

    return await service.update(
        employee_id=employee_id,
        employee=employee,
    )


# =============================================================================
# DELETE
# =============================================================================

@router.delete(
    "/{employee_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete employee",
    description="Delete an existing employee.",
)
async def delete_employee(
    employee_id: str,
    service: EmployeeService = Depends(get_employee_service),
) -> Response:
    """
    Delete an employee.

    ResourceNotFoundError is handled globally.
    """

    await service.delete(employee_id)

    return Response(
        status_code=status.HTTP_204_NO_CONTENT,
    )