from __future__ import annotations

from collections.abc import Sequence

import structlog
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ResourceAlreadyExistsError,ResourceNotFoundError
from app.domain.schemas.employee import EmployeeCreate,EmployeeResponse,EmployeeUpdate
from app.infrastructure.cache.employee import EmployeeCache
from app.repositories.employee import EmployeeRepository
from opentelemetry import trace

from app.core.observability.metrics import (
    EMPLOYEE_CREATE_TOTAL,
    EMPLOYEE_GET_TOTAL,
    EMPLOYEE_UPDATE_TOTAL,
    EMPLOYEE_DELETE_TOTAL,
    EMPLOYEE_CACHE_HITS_TOTAL,
    EMPLOYEE_CACHE_MISSES_TOTAL,
)


tracer = trace.get_tracer(
    "travel-reimbursement.employee"
)


logger = structlog.get_logger(__name__)


class EmployeeService:
    """
    Business logic for Employee operations.

    Responsibilities:
        - Validate business-level conditions
        - Coordinate repository/database operations
        - Coordinate Redis cache operations
        - Convert ORM models to response schemas
        - Raise domain/application exceptions

    Transaction ownership:
        The database session lifecycle and commit/rollback are
        intentionally owned by the FastAPI database dependency.

    PostgreSQL:
        Source of truth.

    Redis:
        Read-through cache and best-effort cache layer.

    Redis failures must never make Employee CRUD unavailable.
    """

    def __init__(self,session: AsyncSession,cache: EmployeeCache,repository: EmployeeRepository | None = None) -> None:
        self._session = session
        self._repository = repository or EmployeeRepository(session)
        self._cache = cache

    # =========================================================================
    # CREATE
    # =========================================================================

    async def create(self, employee: EmployeeCreate) -> EmployeeResponse:
        """
        Create a new employee.

        Flow:

            1. Check PostgreSQL for existing employee.
            2. Create employee.
            3. Flush database changes.
            4. Convert ORM model to response schema.
            5. Populate Redis cache.

        Raises:
            ResourceAlreadyExistsError:
                Employee ID already exists.
        """

        logger.info( "Creating employee", employee_id=employee.id )
        EMPLOYEE_CREATE_TOTAL.inc()
        
        with tracer.start_as_current_span("employee.create") as span:
            span.set_attribute("employee.id", employee.id)
            span.set_attribute("employee.grade",employee.grade.value)
            span.set_attribute("employee.department",employee.department)

            # ---------------------------------------------------------------------
            # Check existing employee
            # ---------------------------------------------------------------------

            existing_employee = await self._repository.get_by_id(employee.id)

            if existing_employee is not None:
                logger.warning("Employee already exists",employee_id=employee.id,)
                span.set_attribute("employee.created",False)

                raise ResourceAlreadyExistsError( resource="Employee",identifier=employee.id,)

            # ---------------------------------------------------------------------
            # Create database record
            # ---------------------------------------------------------------------

            try:
                db_employee = await self._repository.create(
                    employee
                )

            except IntegrityError as exc:
                # Handles concurrent duplicate requests where two requests
                # pass the get_by_id() check simultaneously.
                logger.warning(
                    "Employee creation failed because employee already exists",
                    employee_id=employee.id,
                )

                raise ResourceAlreadyExistsError(
                    resource="Employee",
                    identifier=employee.id,
                ) from exc

            # ---------------------------------------------------------------------
            # Convert ORM → Pydantic
            # ---------------------------------------------------------------------

            response = EmployeeResponse.model_validate(db_employee)

            # ---------------------------------------------------------------------
            # Populate cache
            # ---------------------------------------------------------------------

            await self._set_cache(response)
            span.set_attribute("employee.created",True)

            logger.info("Employee created successfully",employee_id=employee.id,)

            return response

    # =========================================================================
    # GET BY ID
    # =========================================================================

    async def get_by_id(
        self,
        employee_id: str,
    ) -> EmployeeResponse:
        """
        Retrieve an employee by ID.

        Read strategy:

            Redis
              ↓
            HIT  → return immediately
              ↓
            MISS
              ↓
            PostgreSQL
              ↓
            Populate Redis
              ↓
            Return employee

        Raises:
            ResourceNotFoundError:
                Employee does not exist.
        """

        logger.debug(
            "Fetching employee",
            employee_id=employee_id,
        )
        EMPLOYEE_GET_TOTAL.inc()
        
        with tracer.start_as_current_span("employee.get") as span:
            span.set_attribute("employee.id",employee_id,)
            cache_result = await self._cache.get(employee_id)
            span.set_attribute("cache.hit",cache_result.hit)
            span.set_attribute("cache.available",cache_result.available)

            if cache_result.hit and cache_result.value is not None:
                EMPLOYEE_CACHE_HITS_TOTAL.inc()
                span.set_attribute("employee.source","redis")
                logger.info("Employee cache hit",employee_id=employee_id)

                return cache_result.value

            # ---------------------------------------------------------------------
            # Cache MISS
            # ---------------------------------------------------------------------
            EMPLOYEE_CACHE_MISSES_TOTAL.inc()
            span.set_attribute("employee.source","postgres",)
            logger.info("Employee cache miss",employee_id=employee_id,cache_available=cache_result.available,)

            # ---------------------------------------------------------------------
            # 2. PostgreSQL
            # ---------------------------------------------------------------------

            db_employee = await self._repository.get_by_id(employee_id)

            if db_employee is None:
                span.set_attribute("employee.found",False,)
                logger.info("Employee not found",employee_id=employee_id,)

                raise ResourceNotFoundError(resource="Employee",identifier=employee_id)

            # ---------------------------------------------------------------------
            # ORM → Pydantic
            # ---------------------------------------------------------------------
            span.set_attribute("employee.found",True)
            response = EmployeeResponse.model_validate(db_employee)

            # ---------------------------------------------------------------------
            # 3. Populate Redis
            # ---------------------------------------------------------------------
            await self._set_cache(response)
            return response

    # =========================================================================
    # GET ALL
    # =========================================================================

    async def get_all(
        self,
        offset: int = 0,
        limit: int = 100,
    ) -> Sequence[EmployeeResponse]:
        """
        Retrieve employees using offset-based pagination.

        Employee list results are intentionally not cached initially.

        Individual employee caching provides most of the benefit while
        avoiding complex list-cache invalidation.
        """

        logger.debug(
            "Fetching employees",
            offset=offset,
            limit=limit,
        )

        employees = await self._repository.list_all(
            offset=offset,
            limit=limit,
        )

        return [
            EmployeeResponse.model_validate(employee)
            for employee in employees
        ]

    # =========================================================================
    # UPDATE
    # =========================================================================

    async def update(self,employee_id: str,employee: EmployeeUpdate ) -> EmployeeResponse:
        """
        Partially update an employee.

        Only fields supplied by the client are modified.

        Cache strategy:

            PostgreSQL UPDATE
                  ↓
            Updated response
                  ↓
            Redis SET

        Raises:
            ResourceNotFoundError:
                Employee does not exist.
        """

        logger.info(
            "Updating employee",
            employee_id=employee_id,
        )
        
        EMPLOYEE_UPDATE_TOTAL.inc()
        
        with tracer.start_as_current_span("employee.update" ) as span:
            span.set_attribute("employee.id",employee_id)

            # ---------------------------------------------------------------------
            # Find employee
            # ---------------------------------------------------------------------

            db_employee = await self._repository.get_by_id(employee_id)

            if db_employee is None:

                logger.info("Employee not found for update",employee_id=employee_id)
                span.set_attribute("employee.found", False)
                raise ResourceNotFoundError(resource="Employee",identifier=employee_id)

            # ---------------------------------------------------------------------
            # Extract supplied fields
            # ---------------------------------------------------------------------
            
            span.set_attribute("employee.found", True)
            update_data = employee.model_dump(exclude_unset=True )

            # ---------------------------------------------------------------------
            # Prevent empty PATCH
            # ---------------------------------------------------------------------

            if not update_data:
                logger.warning(
                    "Employee update contains no fields",
                    employee_id=employee_id,
                )

                return EmployeeResponse.model_validate(
                    db_employee
                )

            # ---------------------------------------------------------------------
            # Apply changes
            # ---------------------------------------------------------------------
            
            span.set_attribute("employee.found",True)

            if "name" in update_data:
                db_employee.name = update_data["name"]

            if "grade" in update_data:
                db_employee.grade = update_data["grade"].value

            if "department" in update_data:
                db_employee.department = update_data["department"]

            # ---------------------------------------------------------------------
            # Persist changes
            # ---------------------------------------------------------------------

            updated_employee = await self._repository.update(
                db_employee
            )

            # ---------------------------------------------------------------------
            # ORM → Pydantic
            # ---------------------------------------------------------------------

            response = EmployeeResponse.model_validate(
                updated_employee
            )

            # ---------------------------------------------------------------------
            # Update Redis
            # ---------------------------------------------------------------------

            await self._set_cache(
                response
            )

            logger.info(
                "Employee updated successfully",
                employee_id=employee_id,
            )

            return response

    # =========================================================================
    # DELETE
    # =========================================================================

    async def delete(self,employee_id: str) -> None:
        """
        Delete an employee.

        Flow:

            PostgreSQL DELETE
                  ↓
            Redis DELETE

        Raises:
            ResourceNotFoundError:
                Employee does not exist.
        """

        logger.info("Deleting employee",employee_id=employee_id)
        EMPLOYEE_DELETE_TOTAL.inc()
        with tracer.start_as_current_span("employee.delete") as span:

            # ---------------------------------------------------------------------
            # Find employee
            # ---------------------------------------------------------------------
            span.set_attribute("employee.id",employee_id,)
            db_employee = await self._repository.get_by_id(employee_id)

            if db_employee is None:
                logger.info( "Employee not found for deletion", employee_id=employee_id,)
                span.set_attribute("employee.found",False, )
                raise ResourceNotFoundError( resource="Employee", identifier=employee_id,)

            # ---------------------------------------------------------------------
            # Delete database record
            # ---------------------------------------------------------------------

            await self._repository.delete( db_employee)

            # ---------------------------------------------------------------------
            # Invalidate Redis
            # ---------------------------------------------------------------------

            await self._delete_cache(employee_id)
            logger.info("Employee deleted successfully",employee_id=employee_id)

    # =========================================================================
    # CACHE HELPERS
    # =========================================================================

    async def _set_cache(self,employee: EmployeeResponse) -> None:
        """
        Best-effort cache population.

        Redis is not the source of truth.

        A Redis failure must never turn a successful PostgreSQL
        operation into an API failure.
        """

        try:
            await self._cache.set(employee)
            logger.debug("Employee cache populated",employee_id=employee.id)

        except Exception:
            logger.exception("Failed to populate employee cache", employee_id=employee.id)

    async def _delete_cache(self,employee_id: str) -> None:
        """
        Best-effort cache invalidation.
        """

        try:
            await self._cache.delete(employee_id)
            logger.debug("Employee cache invalidated",employee_id=employee_id)

        except Exception:
            logger.exception("Failed to invalidate employee cache",employee_id=employee_id)