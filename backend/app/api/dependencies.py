from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession
from app.config import settings

from app.infrastructure.database import get_db_session

from app.services.employee import EmployeeService
from app.services.claim import ClaimService
from app.services.expense import ExpenseService
from app.services.receipt import ReceiptService
from app.infrastructure.storage.minio import MinioStorageService

from app.infrastructure.cache.employee import EmployeeCache
from app.infrastructure.redis import redis_client
from app.repositories.claim import ClaimRepository
from app.repositories.employee import EmployeeRepository
from app.repositories.expense import ExpenseRepository
from app.repositories.receipt import ReceiptRepository

from app.application.usecases.process_claim import ProcessClaimUseCase
from app.agents.workflows.factory import create_reimbursement_graph



async def get_claim_service(
    session: AsyncSession = Depends(get_db_session),
) -> ClaimService:
    """
    Provide ClaimService for API requests.
    """

    return ClaimService(
        session=session,
        repository=ClaimRepository(session=session),
        employee_repository=EmployeeRepository(session)
    )
    
# ==============================================================
# EXPENSE REPOSITORY
# ==============================================================


def get_expense_repository(
    db: AsyncSession = Depends(
        get_db_session,
    ),
) -> ExpenseRepository:
    """
    Provide ExpenseRepository.
    """

    return ExpenseRepository(
        db,
    )


# ==============================================================
# RECEIPT REPOSITORY
# ==============================================================


def get_receipt_repository(
    db: AsyncSession = Depends(
        get_db_session,
    ),
) -> ReceiptRepository:
    """
    Provide ReceiptRepository.
    """

    return ReceiptRepository(
        db,
    )


# ==============================================================
# MINIO STORAGE
# ==============================================================


def get_object_storage() -> MinioStorageService:
    """
    Provide the MinIO-backed object storage service.

    The storage service is intentionally created separately
    from ReceiptService so the application layer does not
    depend directly on MinIO implementation details.
    """

    return MinioStorageService(
        endpoint=(
            settings.STORAGE_ENDPOINT
            or settings.MINIO_ENDPOINT
        ),
        access_key=(
            settings.STORAGE_ACCESS_KEY
            or settings.MINIO_ACCESS_KEY
        ),
        secret_key=(
            settings.STORAGE_SECRET_KEY
            or settings.MINIO_SECRET_KEY
        ),
        bucket_name=(
            settings.STORAGE_BUCKET_NAME
            or settings.MINIO_BUCKET
        ),
        secure=settings.MINIO_SECURE,
        region=settings.STORAGE_REGION,
    )


# ==============================================================
# RECEIPT SERVICE
# ==============================================================


def get_receipt_service(
    db: AsyncSession = Depends(
        get_db_session,
    ),
    receipt_repository: ReceiptRepository = Depends(
        get_receipt_repository,
    ),
    expense_repository: ExpenseRepository = Depends(
        get_expense_repository,
    ),
    storage: MinioStorageService = Depends(
        get_object_storage,
    ),
) -> ReceiptService:
    """
    Provide the production ReceiptService.

    Dependency graph:

        DB Session
            │
            ├── ReceiptRepository
            │
            ├── ExpenseRepository
            │
            └── MinIOStorageService
                       │
                       ▼
                ReceiptService
    """

    return ReceiptService(
        session=db,
        repository=receipt_repository,
        expense_repository=expense_repository,
        storage=storage,
    )
    
# ==============================================================
# EXPENSE SERVICE
# ==============================================================

async def get_expense_service(
    session: AsyncSession = Depends(get_db_session),
) -> ExpenseService:

    return ExpenseService(
        session=session,
        repository=ExpenseRepository(session),
        claim_repository=ClaimRepository(session),
    )

def get_employee_cache() -> EmployeeCache:
    return EmployeeCache(redis_client)

def get_employee_service(
    session: AsyncSession = Depends(get_db_session), cache: EmployeeCache = Depends(get_employee_cache),
) -> EmployeeService:
    """
    Provide an EmployeeService instance for the current request.

    FastAPI creates the database session through
    get_db_session() and injects it into the service.
    """

    return EmployeeService(session = session, cache=cache,)

def get_process_claim_use_case(request: Request, session: AsyncSession = Depends(get_db_session)) -> ProcessClaimUseCase:
    claim_repository = ClaimRepository(session=session)
    employee_repository = EmployeeRepository(session=session)
    checkpointer = request.app.state.checkpointer
    
    graph = create_reimbursement_graph(claim_repository=claim_repository, employee_repository=employee_repository, checkpointer=checkpointer)
    return ProcessClaimUseCase(reimbursement_graph=graph)