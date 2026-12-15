"""
Fixed-window rate limiting middleware backed by the shared cache.

Falls back to the in-process cache when Redis is unavailable, so the limiter
still protects each worker. Limits are configured through
``settings.rate_limit_requests`` / ``settings.rate_limit_period``.
"""

from __future__ import annotations

import os
import sys
import time

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from app.cache.redis_cache import cache
from app.config import settings
from app.logging_config import get_logger

logger = get_logger(__name__)

_EXEMPT_PATHS = {
    "/health",
    "/health/live",
    "/health/ready",
    "/metrics",
    "/docs",
    "/redoc",
    "/openapi.json",
}
_EXEMPT_PREFIXES = ("/docs", "/redoc", "/openapi")


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Per-client-IP request throttling."""

    def _client_key(self, request: Request) -> str:
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            ip = forwarded.split(",")[0].strip()
        elif request.client:
            ip = request.client.host
        else:
            ip = "unknown"
        return ip

    async def dispatch(self, request: Request, call_next):
        if (
            settings.is_testing
            or os.environ.get("PYTEST_CURRENT_TEST")
            or "pytest" in sys.modules
            or not settings.rate_limit_enabled
        ):
            return await call_next(request)

        path = request.url.path
        if path in _EXEMPT_PATHS or path.startswith(_EXEMPT_PREFIXES) or request.method == "OPTIONS":
            return await call_next(request)

        limit = max(1, settings.rate_limit_requests)
        period = max(1, settings.rate_limit_period)

        window = int(time.time() // period)
        key = f"ratelimit:{self._client_key(request)}:{window}"

        try:
            current = cache.incr(key, 1, ttl=period)
        except Exception as exc:  # pragma: no cover - cache guards internally
            logger.warning("Rate limiter unavailable: %s", exc)
            return await call_next(request)

        remaining = max(0, limit - current)
        headers = {
            "X-RateLimit-Limit": str(limit),
            "X-RateLimit-Remaining": str(remaining),
            "X-RateLimit-Reset": str((window + 1) * period),
        }

        if current > limit:
            retry_after = max(1, (window + 1) * period - int(time.time()))
            headers["Retry-After"] = str(retry_after)
            logger.warning("Rate limit exceeded for %s on %s", self._client_key(request), path)
            try:
                from app.monitoring.metrics import rate_limited

                rate_limited()
            except Exception:  # pragma: no cover - metrics are optional
                pass
            return JSONResponse(
                status_code=429,
                content={
                    "detail": "Rate limit exceeded. Please retry later.",
                    "error_code": "RATE_LIMIT_EXCEEDED",
                    "retry_after": retry_after,
                },
                headers=headers,
            )

        response = await call_next(request)
        for key_name, value in headers.items():
            response.headers.setdefault(key_name, value)
        return response
