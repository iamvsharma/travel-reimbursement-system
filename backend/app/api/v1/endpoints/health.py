import asyncio
import time
from typing import Any, Awaitable, Callable

import structlog
from fastapi import APIRouter, Request, status
from fastapi.responses import JSONResponse

from app.infrastructure.database import check_postgres
from app.infrastructure.redis import check_redis


logger = structlog.get_logger()

router = APIRouter()


# ============================================================
# TYPES
# ============================================================

HealthCheck = Callable[[], Awaitable[bool]]


# ============================================================
# SINGLE SERVICE CHECK
# ============================================================

async def run_health_check(
    name: str,
    check: HealthCheck,
    timeout: float = 2.0,
) -> dict[str, Any]:
    """
    Execute a dependency health check with a timeout.

    Returns:
        {
            "status": "up" | "down",
            "latency_ms": int
        }
    """

    start_time = time.perf_counter()

    try:
        healthy = await asyncio.wait_for(
            check(),
            timeout=timeout,
        )

        latency_ms = round(
            (time.perf_counter() - start_time) * 1000,
            2,
        )

        if healthy:
            return {
                "status": "up",
                "latency_ms": latency_ms,
            }

        return {
            "status": "down",
            "latency_ms": latency_ms,
        }

    except asyncio.TimeoutError:

        latency_ms = round(
            (time.perf_counter() - start_time) * 1000,
            2,
        )

        logger.error(
            "Health check timed out",
            service=name,
            timeout_seconds=timeout,
        )

        return {
            "status": "down",
            "latency_ms": latency_ms,
        }

    except Exception:

        latency_ms = round(
            (time.perf_counter() - start_time) * 1000,
            2,
        )

        logger.exception(
            "Health check failed",
            service=name,
        )

        return {
            "status": "down",
            "latency_ms": latency_ms,
        }


# ============================================================
# READINESS
# ============================================================

@router.get(
    "/ready",
    status_code=status.HTTP_200_OK,
    tags=["Health"],
)
async def readiness_check(
    request: Request,
):
    """
    Readiness endpoint.

    Verifies that all critical dependencies required by the
    application are available.

    Returns:
        200 -> Application is ready.
        503 -> Application is not ready.
    """

    minio = request.app.state.minio

    # --------------------------------------------------------
    # Run dependency checks concurrently
    # --------------------------------------------------------

    postgres_result, redis_result, minio_result = await asyncio.gather(
        run_health_check(
            name="postgres",
            check=check_postgres,
        ),
        run_health_check(
            name="redis",
            check=check_redis,
        ),
        run_health_check(
            name="minio",
            check=minio.check_health,
        ),
    )

    services = {
        "postgres": postgres_result,
        "redis": redis_result,
        "minio": minio_result,
    }

    # --------------------------------------------------------
    # Determine readiness
    # --------------------------------------------------------

    required_services = {
        "postgres": postgres_result,
        "redis": redis_result,
        "minio": minio_result,
    }

    ready = all(
        service["status"] == "up"
        for service in required_services.values()
    )

    # --------------------------------------------------------
    # Not ready
    # --------------------------------------------------------

    if not ready:

        logger.warning(
            "Application is not ready",
            services=services,
        )

        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={
                "status": "not_ready",
                "service": "travel-reimbursement-mas",
                "services": services,
            },
        )

    # --------------------------------------------------------
    # Ready
    # --------------------------------------------------------

    logger.debug(
        "Application readiness check passed",
        services=services,
    )

    return {
        "status": "ready",
        "service": "travel-reimbursement-mas",
        "services": services,
    }