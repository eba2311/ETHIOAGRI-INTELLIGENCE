"""Background workers package — Phase 17."""

from app.workers.celery_app import celery_app  # noqa: F401

__all__ = ["celery_app"]
