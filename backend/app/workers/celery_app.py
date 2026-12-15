"""
Celery application for ETHIOAGRI INTELLIGENCE background tasks.

Run a worker:
    celery -A app.workers.celery_app.celery_app worker -l info -Q default,reports

Run the beat scheduler:
    celery -A app.workers.celery_app.celery_app beat -l info
"""

from celery import Celery
from celery.schedules import crontab

from app.config import settings

celery_app = Celery(
    "ethioagri",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=["app.workers.tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="Africa/Addis_Ababa",
    enable_utc=True,
    task_track_started=settings.celery_task_track_started,
    task_time_limit=settings.celery_task_time_limit,
    task_soft_time_limit=settings.celery_task_soft_time_limit,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=200,
    broker_connection_retry_on_startup=True,
    result_expires=3600,
    task_default_queue="default",
    task_routes={
        "app.workers.tasks.refresh_forecasts": {"queue": "default"},
        "app.workers.tasks.cleanup_audit_logs": {"queue": "default"},
    },
)

# Periodic jobs
celery_app.conf.beat_schedule = {
    "refresh-forecasts-nightly": {
        "task": "app.workers.tasks.refresh_forecasts",
        "schedule": crontab(hour=2, minute=0),
        "kwargs": {"horizon_days": 30},
    },
    "system-health-snapshot-hourly": {
        "task": "app.workers.tasks.system_health_snapshot",
        "schedule": crontab(minute=5),
    },
    "cleanup-audit-logs-weekly": {
        "task": "app.workers.tasks.cleanup_audit_logs",
        "schedule": crontab(hour=3, minute=30, day_of_week=0),
        "kwargs": {"days": settings.audit_log_retention_days},
    },
    "cleanup-expired-tokens-daily": {
        "task": "app.workers.tasks.cleanup_expired_records",
        "schedule": crontab(hour=4, minute=0),
    },
    "generate-low-stock-notifications": {
        "task": "app.workers.tasks.generate_low_stock_notifications",
        "schedule": crontab(hour=7, minute=0),
        "kwargs": {"limit": 5},
    },
    "deliver-push-notifications": {
        "task": "app.workers.tasks.deliver_push_notifications",
        "schedule": crontab(minute="*/5"),
        "kwargs": {"batch_size": 200},
    },
}

__all__ = ["celery_app"]
