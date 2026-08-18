from __future__ import annotations

from redis.asyncio import Redis

from app.domain.schemas.employee import EmployeeResponse
from app.infrastructure.cache.result import CacheResult

from app.core.observability.metrics import (
    EMPLOYEE_CACHE_ERRORS_TOTAL,
    EMPLOYEE_CACHE_SETS_TOTAL,
    EMPLOYEE_CACHE_INVALIDATIONS_TOTAL,
)


class EmployeeCache:
    PREFIX = "employee:v1"
    def __init__(self,redis: Redis,ttl: int = 300) -> None:
        self._redis = redis
        self._ttl = ttl

    @classmethod
    def _key(cls, employee_id: str) -> str:
        return f"{cls.PREFIX}:{employee_id}"

    async def get(self,employee_id: str) -> CacheResult[EmployeeResponse]:
        key = self._key(employee_id)
        try:
            cached = await self._redis.get(key)
        except Exception:
            return CacheResult(value=None, hit=False,available=False)

        # Cache MISS
        if cached is None:
            return CacheResult(value=None,hit=False,available=True,)

        # Cache HIT
        try:
            employee = EmployeeResponse.model_validate_json(cached)

            return CacheResult(value=employee,hit=True,available=True,)

        except Exception:
            try:
                await self._redis.delete(key)
            except Exception:
                pass

            return CacheResult(value=None,hit=False,available=True,)
        

    async def set(self,employee: EmployeeResponse,) -> None:

        try:
            await self._redis.set(
                self._key(employee.id),
                employee.model_dump_json(),ex=self._ttl,)
            
            EMPLOYEE_CACHE_SETS_TOTAL.inc()

        except Exception:
            EMPLOYEE_CACHE_ERRORS_TOTAL.inc()
            

    async def delete(
        self,
        employee_id: str,
    ) -> None:
        EMPLOYEE_CACHE_INVALIDATIONS_TOTAL.inc()
        try:
            await self._redis.delete(
                self._key(employee_id)
            )

        except Exception:
            EMPLOYEE_CACHE_ERRORS_TOTAL.inc()
            