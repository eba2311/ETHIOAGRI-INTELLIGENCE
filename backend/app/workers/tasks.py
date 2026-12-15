"""
Celery tasks for ETHIOAGRI INTELLIGENCE.

Tasks are intentionally defensive: any optional dependency or external system
(SMTP, Redis, model artifacts) may be absent, and failures must be logged
rather than crashing the worker.
"""

from __future__ import annotations

import smtplib
from datetime import datetime, timedelta
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Any, Dict, Optional

from app.cache.redis_cache import cache
from app.config import settings
from app.logging_config import get_logger
from app.workers.celery_app import celery_app

logger = get_logger(__name__)


def _db_session():
    from app.database.database import SessionLocal

    return SessionLocal()


@celery_app.task(name="app.workers.tasks.ping")
def ping() -> Dict[str, Any]:
    """Liveness probe for the worker pool."""
    return {"status": "ok", "timestamp": datetime.utcnow().isoformat()}


@celery_app.task(
    name="app.workers.tasks.send_email",
    bind=True,
    max_retries=3,
    default_retry_delay=60,
)
def send_email(self, to: str, subject: str, body: str, html: Optional[str] = None) -> Dict[str, Any]:
    """Send a plain-text / HTML email using the configured SMTP server."""
    if not settings.smtp_user or not settings.smtp_password:
        logger.warning("SMTP not configured; skipping email to %s", to)
        return {"sent": False, "reason": "smtp_not_configured"}

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = f"{settings.emails_from_name} <{settings.emails_from_email}>"
        msg["To"] = to
        msg.attach(MIMEText(body, "plain"))
        if html:
            msg.attach(MIMEText(html, "html"))

        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=30) as server:
            server.starttls()
            server.login(settings.smtp_user, settings.smtp_password)
            server.sendmail(settings.emails_from_email, [to], msg.as_string())

        logger.info("Email sent to %s", to)
        return {"sent": True, "to": to}
    except Exception as exc:  # pragma: no cover - network dependent
        logger.error("Email send failed: %s", exc)
        raise self.retry(exc=exc)


@celery_app.task(name="app.workers.tasks.refresh_forecasts")
def refresh_forecasts(horizon_days: int = 30) -> Dict[str, Any]:
    """Recompute demand forecasts for all active products and cache them."""
    db = _db_session()
    try:
        from app.services.analytics_service import DemandForecastService

        results = DemandForecastService.forecast_all_products(db, horizon_days=horizon_days)
        cache.set(
            f"forecasts:all:{horizon_days}",
            {"generated_at": datetime.utcnow().isoformat(), "count": len(results), "results": results},
            ttl=86400,
        )
        logger.info("Refreshed forecasts for %s products", len(results))
        return {"products": len(results), "horizon_days": horizon_days}
    except Exception as exc:
        logger.error("Forecast refresh failed: %s", exc, exc_info=True)
        return {"error": str(exc)}
    finally:
        db.close()


@celery_app.task(name="app.workers.tasks.system_health_snapshot")
def system_health_snapshot() -> Dict[str, Any]:
    """Capture row counts and cache status for operational dashboards."""
    db = _db_session()
    try:
        from app.models.user import User
        from app.models.product import Product
        from app.models.forecast import Forecast
        from app.models.inventory import InventoryStock

        snapshot = {
            "timestamp": datetime.utcnow().isoformat(),
            "users": db.query(User).count(),
            "products": db.query(Product).count(),
            "forecasts": db.query(Forecast).count(),
            "inventory_records": db.query(InventoryStock).count(),
            "cache": cache.stats(),
        }
        cache.set("system:health:snapshot", snapshot, ttl=3600)
        return snapshot
    except Exception as exc:
        logger.error("Health snapshot failed: %s", exc, exc_info=True)
        return {"error": str(exc)}
    finally:
        db.close()


@celery_app.task(name="app.workers.tasks.cleanup_audit_logs")
def cleanup_audit_logs(days: int = 365) -> Dict[str, Any]:
    """Delete audit log rows older than the retention window."""
    db = _db_session()
    try:
        from app.models.audit_log import AuditLog

        cutoff = datetime.utcnow() - timedelta(days=days)
        deleted = (
            db.query(AuditLog)
            .filter(AuditLog.timestamp < cutoff)
            .delete(synchronize_session=False)
        )
        db.commit()
        logger.info("Deleted %s audit log rows older than %s days", deleted, days)
        return {"deleted": deleted, "cutoff": cutoff.isoformat()}
    except Exception as exc:
        db.rollback()
        logger.error("Audit log cleanup failed: %s", exc, exc_info=True)
        return {"error": str(exc)}
    finally:
        db.close()


@celery_app.task(name="app.workers.tasks.cleanup_expired_records")
def cleanup_expired_records() -> Dict[str, Any]:
    """Housekeeping: drop stale cache entries and short-lived artifacts."""
    purged = cache.delete_pattern("forecasts:all:*")
    logger.info("Cleared %s cached forecast sets", purged)
    return {"cache_keys_deleted": purged}


@celery_app.task(name="app.workers.tasks.generate_low_stock_notifications")
def generate_low_stock_notifications(limit: int = 5) -> Dict[str, Any]:
    """Queue low-stock push notifications for every user with active devices."""
    from app.models.inventory import InventoryStock
    from app.models.mobile_api import MobileDevice
    from app.services.mobile_api_service import MobileDeviceService

    db = _db_session()
    try:
        low_stocks = (
            db.query(InventoryStock)
            .filter(
                InventoryStock.quantity_in_stock <= InventoryStock.reorder_point,
                InventoryStock.is_active == True,
            )
            .order_by(InventoryStock.quantity_in_stock.asc())
            .limit(limit)
            .all()
        )
        if not low_stocks:
            return {"low_stock_items": 0, "notifications": 0, "users": 0}

        names = [
            f"{(s.product.name if s.product else f'product {s.product_id}')} "
            f"({s.quantity_in_stock:g}/{s.reorder_point:g})"
            for s in low_stocks
        ]
        body = f"{len(low_stocks)} item(s) at or below reorder point: " + ", ".join(names)

        user_ids = [
            user_id
            for (user_id,) in db.query(MobileDevice.user_id)
            .filter(MobileDevice.is_active == True, MobileDevice.notify_low_stock == True)
            .distinct()
            .all()
        ]

        queued = 0
        for user_id in user_ids:
            queued += len(
                MobileDeviceService.send_push(
                    db,
                    user_id=user_id,
                    notification_type="low_stock",
                    title="Low stock alert",
                    body=body,
                    data={
                        "stock_ids": [s.id for s in low_stocks],
                        "product_ids": [s.product_id for s in low_stocks],
                    },
                )
            )

        db.commit()
        logger.info(
            "Low-stock notifications queued: users=%s notifications=%s",
            len(user_ids),
            queued,
        )
        return {
            "low_stock_items": len(low_stocks),
            "notifications": queued,
            "users": len(user_ids),
        }
    except Exception as exc:
        db.rollback()
        logger.error("Low-stock notification task failed: %s", exc, exc_info=True)
        return {"error": str(exc)}
    finally:
        db.close()


EXPO_PUSH_URL = "https://exp.host/--/api/v2/push/send"
_EXPO_TOKEN_PREFIXES = ("ExponentPushToken[", "ExpoPushToken[")


@celery_app.task(name="app.workers.tasks.deliver_push_notifications")
def deliver_push_notifications(batch_size: int = 100) -> Dict[str, Any]:
    """
    Deliver queued mobile push notifications through the Expo Push API.

    Notifications are persisted by :class:`MobileDeviceService` with status
    ``PENDING``; this task claims a batch, sends it, and records the outcome.
    Devices with unsupported tokens or inactive status are marked ``FAILED``
    so they are not retried forever. Transient HTTP failures leave rows
    ``PENDING`` for the next beat run.
    """
    import requests

    from app.models.mobile_api import MobileDevice, PushNotification

    db = _db_session()
    try:
        pending = (
            db.query(PushNotification)
            .filter(PushNotification.status == "PENDING")
            .order_by(PushNotification.created_at.asc())
            .limit(batch_size)
            .all()
        )
        if not pending:
            return {"sent": 0, "failed": 0, "pending": 0}

        token_to_notifications: Dict[str, list] = {}
        failed = 0
        now = datetime.utcnow()

        for notif in pending:
            device = db.get(MobileDevice, notif.device_id)
            if device is None or not device.is_active:
                notif.status = "FAILED"
                notif.error_message = "Device missing or inactive"
                failed += 1
                continue
            token = (device.device_token or "").strip()
            if not token.startswith(_EXPO_TOKEN_PREFIXES):
                notif.status = "FAILED"
                notif.error_message = "Unsupported push token format"
                failed += 1
                continue
            token_to_notifications.setdefault(token, []).append(notif)

        if not token_to_notifications:
            db.commit()
            return {"sent": 0, "failed": failed, "pending": 0}

        messages = []
        for token, notifs in token_to_notifications.items():
            latest = notifs[-1]
            messages.append(
                {
                    "to": token,
                    "title": latest.title,
                    "body": latest.body,
                    "data": latest.data or {},
                    "sound": "default",
                }
            )

        try:
            response = requests.post(EXPO_PUSH_URL, json=messages, timeout=20)
            response.raise_for_status()
            receipts = response.json().get("data", [])
        except Exception as exc:
            logger.error("Push delivery request failed: %s", exc, exc_info=True)
            return {"error": str(exc), "sent": 0, "failed": failed, "pending": len(pending)}

        sent = 0
        for message, receipt in zip(messages, receipts):
            ok = receipt.get("status") == "ok"
            token = message["to"]
            for notif in token_to_notifications.get(token, []):
                if ok:
                    notif.status = "SENT"
                    notif.sent_at = now
                    sent += 1
                else:
                    notif.status = "FAILED"
                    notif.error_message = receipt.get("message") or str(
                        receipt.get("details") or receipt
                    )
                    failed += 1

        db.commit()
        logger.info("Push delivery complete: sent=%s failed=%s", sent, failed)
        return {"sent": sent, "failed": failed, "pending": 0}
    except Exception as exc:  # pragma: no cover - defensive
        db.rollback()
        logger.error("Push delivery task failed: %s", exc, exc_info=True)
        return {"error": str(exc)}
    finally:
        db.close()


@celery_app.task(name="app.workers.tasks.warm_dashboard_cache")
def warm_dashboard_cache() -> Dict[str, Any]:
    """Pre-compute the executive dashboard snapshot into the cache."""
    db = _db_session()
    try:
        from app.models.product import Product
        from app.models.inventory import InventoryStock
        from app.models.purchasing import PurchaseOrder

        payload = {
            "generated_at": datetime.utcnow().isoformat(),
            "products": db.query(Product).count(),
            "inventory_records": db.query(InventoryStock).count(),
            "purchase_orders": db.query(PurchaseOrder).count(),
        }
        cache.set("dashboard:executive:snapshot", payload, ttl=900)
        return payload
    except Exception as exc:
        logger.error("Dashboard cache warm failed: %s", exc, exc_info=True)
        return {"error": str(exc)}
    finally:
        db.close()
