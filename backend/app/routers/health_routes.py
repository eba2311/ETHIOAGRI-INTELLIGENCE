"""
Liveness / readiness probes — Phase 17.

Mounted at the application root (no API prefix) by ``main.py`` so container
orchestrators can reach ``/health/live`` and ``/health/ready`` directly.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.cache.redis_cache import cache
from app.config import settings
from app.logging_config import get_logger

logger = get_logger(__name__)

router = APIRouter(tags=["System"])


@router.get("/health/live", summary="Liveness probe")
def liveness() -> Dict[str, Any]:
    """Return 200 while the process is running."""
    return {
        "status": "alive",
        "timestamp": datetime.utcnow().isoformat(),
        "version": settings.project_version,
    }


@router.get("/health/ready", summary="Readiness probe")
def readiness() -> JSONResponse:
    """Verify database connectivity and cache availability."""
    checks: Dict[str, Any] = {}
    healthy = True

    # Database
    try:
        from app.database.database import engine

        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        checks["database"] = {"status": "up"}
    except Exception as exc:
        healthy = False
        checks["database"] = {"status": "down", "error": str(exc)}
        logger.error("Readiness: database check failed: %s", exc)

    # Cache (Redis or memory fallback — both count as usable)
    try:
        checks["cache"] = {
            "status": "up" if cache.ping() else "degraded",
            "backend": cache.backend,
        }
    except Exception as exc:
        checks["cache"] = {"status": "degraded", "error": str(exc)}

    payload = {
        "status": "ready" if healthy else "not_ready",
        "timestamp": datetime.utcnow().isoformat(),
        "version": settings.project_version,
        "environment": settings.env,
        "checks": checks,
    }
    return JSONResponse(status_code=200 if healthy else 503, content=payload)


@router.get("/health/details", summary="Detailed health information")
def health_details() -> JSONResponse:
    """Aggregate readiness plus operational counters."""
    readiness_response = readiness()
    try:
        import json

        payload = json.loads(readiness_response.body)
    except Exception:
        payload = {"status": "unknown"}

    payload["cache_stats"] = cache.stats()
    return JSONResponse(status_code=readiness_response.status_code, content=payload)
