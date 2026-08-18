from redis.asyncio import Redis

from app.config import settings


# ============================================================
# REDIS CLIENT
# ============================================================

redis_client = Redis.from_url(
    settings.REDIS_URL,
    encoding="utf-8",
    decode_responses=True,
    socket_connect_timeout=5,
    socket_timeout=5,
    health_check_interval=30,
)


# ============================================================
# REDIS HEALTH CHECK
# ============================================================

async def check_redis() -> bool:
    """
    Check whether Redis is reachable and responding.

    Returns:
        True: Redis is healthy.
        False: Redis is unavailable.
    """

    try:
        return bool(await redis_client.ping())

    except Exception:
        return False


# ============================================================
# REDIS SHUTDOWN
# ============================================================

async def close_redis() -> None:
    """
    Close the Redis connection pool.

    Should be called during FastAPI application shutdown.
    """

    await redis_client.aclose()