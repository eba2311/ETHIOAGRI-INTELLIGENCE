"""
Prometheus metrics instrumentation.

`prometheus_client` is optional; when it is not installed every helper becomes
a cheap no-op so the application still boots. The `/metrics` endpoint is
registered by :func:`setup_metrics`.
"""

from __future__ import annotations

import time
from typing import Any

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.logging_config import get_logger

logger = get_logger(__name__)

try:  # pragma: no cover - optional dependency
    from prometheus_client import (
        CONTENT_TYPE_LATEST,
        Counter,
        Gauge,
        Histogram,
        generate_latest,
    )

    _AVAILABLE = True
except Exception:  # pragma: no cover
    _AVAILABLE = False
    CONTENT_TYPE_LATEST = "text/plain; version=0.0.4; charset=utf-8"

    class _NoopMetric:
        def labels(self, *args: Any, **kwargs: Any) -> "_NoopMetric":
            return self

        def inc(self, *args: Any, **kwargs: Any) -> None:
            return None

        def dec(self, *args: Any, **kwargs: Any) -> None:
            return None

        def observe(self, *args: Any, **kwargs: Any) -> None:
            return None

        def set(self, *args: Any, **kwargs: Any) -> None:
            return None

    def Counter(*args: Any, **kwargs: Any) -> _NoopMetric:  # type: ignore
        return _NoopMetric()

    def Histogram(*args: Any, **kwargs: Any) -> _NoopMetric:  # type: ignore
        return _NoopMetric()

    def Gauge(*args: Any, **kwargs: Any) -> _NoopMetric:  # type: ignore
        return _NoopMetric()

    def generate_latest(*args: Any, **kwargs: Any) -> bytes:  # type: ignore
        return b""


REQUEST_COUNT = Counter(
    "ethioagri_http_requests_total",
    "Total HTTP requests",
    ["method", "path", "status"],
)
REQUEST_LATENCY = Histogram(
    "ethioagri_http_request_duration_seconds",
    "HTTP request latency",
    ["method", "path"],
    buckets=(0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0),
)
REQUESTS_IN_PROGRESS = Gauge(
    "ethioagri_http_requests_in_progress",
    "HTTP requests currently being processed",
)
CACHE_HITS = Counter("ethioagri_cache_hits_total", "Cache hits")
CACHE_MISSES = Counter("ethioagri_cache_misses_total", "Cache misses")
FORECAST_RUNS = Counter(
    "ethioagri_forecast_runs_total",
    "Forecast runs",
    ["model", "status"],
)
DB_QUERIES = Counter("ethioagri_db_queries_total", "Database queries", ["operation"])
RATE_LIMIT_REJECTIONS = Counter(
    "ethioagri_rate_limit_rejections_total",
    "Requests rejected by the rate limiter",
)


def metrics_available() -> bool:
    """Return True when prometheus_client is installed."""
    return _AVAILABLE


def cache_hit() -> None:
    CACHE_HITS.inc()


def cache_miss() -> None:
    CACHE_MISSES.inc()


def rate_limited() -> None:
    RATE_LIMIT_REJECTIONS.inc()


def track_forecast(model: str, success: bool = True) -> None:
    FORECAST_RUNS.labels(model=model, status="success" if success else "failure").inc()


def _normalize_path(request: Request) -> str:
    route = request.scope.get("route")
    path = getattr(route, "path", None)
    if path:
        return path
    return request.url.path


class PrometheusMiddleware(BaseHTTPMiddleware):
    """Record request count, latency and in-flight gauge."""

    async def dispatch(self, request: Request, call_next):
        if request.url.path == "/metrics":
            return await call_next(request)

        method = request.method
        REQUESTS_IN_PROGRESS.inc()
        start = time.perf_counter()
        status_code = 500
        try:
            response = await call_next(request)
            status_code = response.status_code
            return response
        finally:
            duration = time.perf_counter() - start
            path = _normalize_path(request)
            try:
                REQUEST_COUNT.labels(method=method, path=path, status=str(status_code)).inc()
                REQUEST_LATENCY.labels(method=method, path=path).observe(duration)
            finally:
                REQUESTS_IN_PROGRESS.dec()


def setup_metrics(app) -> bool:
    """
    Register the ``/metrics`` endpoint on a FastAPI app.

    Returns True if Prometheus metrics are enabled.
    """
    if not _AVAILABLE:
        logger.warning("prometheus_client not installed; /metrics disabled")
        return False

    @app.get("/metrics", include_in_schema=False, tags=["System"])
    async def metrics_endpoint() -> Response:
        return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)

    logger.info("Prometheus /metrics endpoint enabled")
    return True
