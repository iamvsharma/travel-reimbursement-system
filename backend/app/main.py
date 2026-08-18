from __future__ import annotations

import time
import uuid
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.sqlalchemy import SQLAlchemyInstrumentor
from opentelemetry.instrumentation.redis import RedisInstrumentor

from app.config import settings

from app.api.v1.endpoints.employee import router as employee_router
from app.api.v1.endpoints.claim import router as claim_router
from app.api.v1.endpoints.expense import router as expense_router
from app.api.v1.endpoints.health import router as health_router
from app.api.v1.endpoints.metrics import router as metrics_router
from app.api.v1.endpoints.receipt import router as receipt_router

from app.core.observability import clear_context, configure_logging, set_request_id, set_trace_id
from app.core.observability.tracing import configure_tracing
from app.core.observability.metrics import APPLICATION_INFO, HTTP_REQUESTS_TOTAL, HTTP_REQUEST_DURATION_SECONDS, HTTP_REQUEST_ERRORS_TOTAL

from app.api.exception_handlers import resource_already_exists_handler, resource_not_found_handler, validation_error_handler, employee_not_found_handler, claim_not_found_handler
from app.core.exceptions import ResourceAlreadyExistsError, ResourceNotFoundError, ValidationError
from app.agents.errors.workflow import EmployeeNotFoundError, ClaimNotFoundError

from app.infrastructure.database import check_postgres, close_database, engine
from app.infrastructure.redis import redis_client
from app.infrastructure.storage.minio import MinioStorageService
from app.api.dependencies import get_object_storage
from app.agents.checkpoint.manager import CheckpointManager


configure_logging()
logger = structlog.get_logger()
tracer_provider = configure_tracing()


# =============================================================================
# LIFESPAN
# =============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Manage application-wide infrastructure resources.

    Startup:
        - Register PostgreSQL engine
        - Register Redis client
        - Connect MinIO
        - Validate PostgreSQL
        - Validate Redis
        - Validate MinIO

    Shutdown:
        - Close MinIO
        - Close Redis
        - Dispose PostgreSQL connection pool
    """

    logger.info(
        "Starting Travel Reimbursement MAS backend",
        environment=settings.APP_ENV,
    )

    # =========================================================================
    # STARTUP
    # =========================================================================

    try:

        # ---------------------------------------------------------------------
        # PostgreSQL
        # ---------------------------------------------------------------------

        app.state.db = engine

        logger.info(
            "Checking PostgreSQL connectivity"
        )

        postgres_healthy = await check_postgres()

        if not postgres_healthy:
            raise RuntimeError(
                "PostgreSQL health check failed"
            )

        logger.info(
            "PostgreSQL connection verified"
        )

        # ---------------------------------------------------------------------
        # Redis
        # ---------------------------------------------------------------------

        app.state.redis = redis_client

        logger.info(
            "Checking Redis connectivity"
        )

        try:
            await redis_client.ping()

        except Exception as exc:
            raise RuntimeError(
                "Redis health check failed"
            ) from exc

        logger.info(
            "Redis connection verified"
        )

        # ---------------------------------------------------------------------
        # MinIO
        # ---------------------------------------------------------------------

        logger.info(
            "Initializing MinIO storage"
        )

        storage = get_object_storage()
        await storage.ensure_bucket()
        app.state.storage = storage

        logger.info(
            "MinIO bucket verified",
            bucket=storage.bucket_name,
            endpoint=storage.endpoint,
        )
        
        # ---------------------------------------------------------------------
        # LangGraph CheckpointManager
        # ---------------------------------------------------------------------
        
        checkpoint_manager = CheckpointManager(
            database_url=settings.LANGGRAPH_DATABASE_URL,
        )

        await checkpoint_manager.start()

        app.state.checkpoint_manager = checkpoint_manager
        app.state.checkpointer = checkpoint_manager.checkpointer
        

        # ---------------------------------------------------------------------
        # Startup complete
        # ---------------------------------------------------------------------

        logger.info(
            "Application resources initialized successfully"
        )

        yield

    except Exception:
        logger.exception(
            "Application startup failed"
        )
        raise

    # =========================================================================
    # SHUTDOWN
    # =========================================================================

    finally:

        logger.info(
            "Shutting down Travel Reimbursement MAS backend"
        )
        
        try:
            await checkpoint_manager.close()
        except Exception:
            logger.exception("Failed to shutdown LangGraph Postgres Checkpointer")
        
         # OpenTelemetry
        try:
            tracer_provider.shutdown()
            logger.info("OpenTelemetry tracer provider shut down")

        except Exception:
            logger.exception("Failed to shutdown OpenTelemetry")

        # ---------------------------------------------------------------------
        # MinIO
        # ---------------------------------------------------------------------

        try:
            pass
            # await minio_client.close()

            # logger.info("MinIO client closed")

        except Exception:
            logger.exception(
                "Failed to close MinIO client"
            )

        # ---------------------------------------------------------------------
        # Redis
        # ---------------------------------------------------------------------

        try:
            await redis_client.aclose()

            logger.info(
                "Redis client closed"
            )

        except Exception:
            logger.exception(
                "Failed to close Redis client"
            )

        # ---------------------------------------------------------------------
        # PostgreSQL
        # ---------------------------------------------------------------------

        try:
            await close_database()

            logger.info(
                "PostgreSQL connection pool disposed"
            )

        except Exception:
            logger.exception(
                "Failed to dispose PostgreSQL engine"
            )

        logger.info(
            "Travel Reimbursement MAS backend shutdown complete"
        )


# =============================================================================
# APPLICATION
# =============================================================================

app = FastAPI(
    title="Travel Reimbursement MAS API",
    description=(
        "Multi-Agent system API for validating "
        "corporate travel reimbursement claims"
    ),
    version="0.1.0",
    lifespan=lifespan,
)

APPLICATION_INFO.labels(service="travel-reimbursement-api",environment=settings.APP_ENV,version="0.1.0").set(1)

FastAPIInstrumentor.instrument_app(app)
SQLAlchemyInstrumentor().instrument(engine=engine.sync_engine)
RedisInstrumentor().instrument()


# =============================================================================
# EXCEPTION HANDLERS
# =============================================================================

app.add_exception_handler(ResourceNotFoundError,resource_not_found_handler)

app.add_exception_handler(ResourceAlreadyExistsError,resource_already_exists_handler)
app.add_exception_handler(ValidationError, validation_error_handler)
app.add_exception_handler(EmployeeNotFoundError, employee_not_found_handler)
app.add_exception_handler(ClaimNotFoundError, claim_not_found_handler)


# =============================================================================
# CORS
# =============================================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =============================================================================
# REQUEST LOGGING MIDDLEWARE
# =============================================================================

@app.middleware("http")
async def observability_middleware(request: Request,call_next):
    start_time = time.perf_counter()
    request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    trace_id = request.headers.get("X-Trace-ID") or str(uuid.uuid4())
    set_request_id(request_id)
    set_trace_id(trace_id)
    logger.info("HTTP request started",method=request.method,path=request.url.path)
    response = None

    try:
        response = await call_next(request)
        return response
    except Exception as exc:
        HTTP_REQUEST_ERRORS_TOTAL.labels(method=request.method,path=request.url.path).inc()
        logger.exception( "HTTP request failed", method=request.method, path=request.url.path,error=str(exc))
        raise

    finally:
        duration_seconds = time.perf_counter() - start_time
        duration_ms = int(duration_seconds * 1000)
        status_code = response.status_code if response is not None else 500

        # ================================================================
        # PROMETHEUS
        # ================================================================

        HTTP_REQUESTS_TOTAL.labels(method=request.method,path=request.url.path,status_code=str(status_code)).inc()
        HTTP_REQUEST_DURATION_SECONDS.labels( method=request.method,path=request.url.path,).observe(duration_seconds)

        # ================================================================
        # RESPONSE HEADERS
        # ================================================================

        if response is not None:
            response.headers["X-Request-ID"] = request_id
            response.headers["X-Trace-ID"] = trace_id

        # ================================================================
        # LOG
        # ================================================================

        logger.info("HTTP request completed",method=request.method,path=request.url.path,status_code=status_code,duration_ms=duration_ms)

        clear_context()
# =============================================================================
# ROUTERS
# =============================================================================

app.include_router(health_router,prefix="/api/v1")

app.include_router(employee_router,prefix="/api/v1")
app.include_router(claim_router, prefix="/api/v1")
app.include_router(expense_router, prefix="/api/v1")
app.include_router(metrics_router,prefix="/api/v1")
app.include_router(receipt_router,prefix="/api/v1")