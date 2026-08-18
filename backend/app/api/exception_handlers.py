from fastapi import Request
from fastapi.responses import JSONResponse

from app.core.exceptions import ResourceAlreadyExistsError, ResourceNotFoundError, ValidationError
from app.agents.errors.workflow import EmployeeNotFoundError, ClaimNotFoundError


async def resource_not_found_handler(request: Request,exc: ResourceNotFoundError,) -> JSONResponse:
    """
    Convert ResourceNotFoundError into HTTP 404.
    """

    return JSONResponse(
        status_code=404,
        content={
            "error": {
                "code": exc.code,
                "message": exc.message,
                "details": exc.details,
            }
        },
    )


async def resource_already_exists_handler(request: Request, exc: ResourceAlreadyExistsError) -> JSONResponse:
    """
    Convert ResourceAlreadyExistsError into HTTP 409.
    """

    return JSONResponse(
        status_code=409,
        content={
            "error": {
                "code": exc.code,
                "message": exc.message,
                "details": exc.details,
            }
        },
    )
    

async def validation_error_handler(request: Request,exc: ValidationError) -> JSONResponse:
    """
    Convert ValidationError into HTTP 422.
    """

    return JSONResponse(
        status_code=422,
        content={
            "error": {
                "code": exc.code,
                "message": exc.message,
                "details": exc.details,
            }
        },
    )
    
async def employee_not_found_handler(request: Request,exc: EmployeeNotFoundError,) -> JSONResponse:
    """
    Convert EmployeeNotFoundError into HTTP 404.
    """

    return JSONResponse(
        status_code=404,
        content={
            "error": {
                "code": exc.code,
                "message": exc.message,
                "details": exc.details,
            }
        },
    )
    
async def claim_not_found_handler(request: Request,exc: ClaimNotFoundError,) -> JSONResponse:
    """
    Convert ClaimNotFoundError into HTTP 404.
    """

    return JSONResponse(
        status_code=404,
        content={
            "error": {
                "code": exc.code,
                "message": exc.message,
                "details": exc.details,
            }
        },
    )