"""
External Integration Service — Phase 16

Manage integration configs, fire outbound webhooks,
process inbound external events, run sync jobs,
and handle email / SMS notifications.
"""

import hashlib
import hmac
import json
import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.exceptions import (
    DuplicateRecordError,
    OperationNotAllowedError,
    ResourceNotFoundError,
    ValidationError,
)
from app.models.integration import (
    ExternalEvent,
    IntegrationConfig,
    IntegrationSyncJob,
    WebhookDelivery,
    WebhookRegistration,
)

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Integration Config Service
# ---------------------------------------------------------------------------

class IntegrationConfigService:

    ALLOWED_TYPES = {
        "bank", "accounting", "payment", "logistics",
        "weather", "email", "sms", "erp",
    }
    ALLOWED_PROVIDERS = {
        "sendgrid", "twilio", "stripe", "mpesa",
        "dhl", "ups", "openweathermap", "quickbooks",
        "wave", "sap", "custom",
    }

    @staticmethod
    def create(
        db: Session,
        name: str,
        code: str,
        integration_type: str,
        provider: str,
        credentials: Optional[Dict] = None,
        settings: Optional[Dict] = None,
        description: Optional[str] = None,
        created_by: Optional[int] = None,
    ) -> IntegrationConfig:
        if integration_type not in IntegrationConfigService.ALLOWED_TYPES:
            raise ValidationError(f"Unknown integration type: {integration_type}")
        if provider not in IntegrationConfigService.ALLOWED_PROVIDERS:
            raise ValidationError(f"Unknown provider: {provider}")

        existing = db.query(IntegrationConfig).filter(IntegrationConfig.code == code).first()
        if existing:
            raise DuplicateRecordError(f"Integration '{code}' already exists")

        config = IntegrationConfig(
            name=name,
            code=code,
            integration_type=integration_type,
            provider=provider,
            credentials=credentials,
            settings=settings,
            description=description,
            created_by=created_by,
        )
        db.add(config)
        db.flush()
        logger.info(f"Integration '{code}' created (type={integration_type})")
        return config

    @staticmethod
    def activate(db: Session, config_id: int) -> IntegrationConfig:
        config = db.query(IntegrationConfig).filter(IntegrationConfig.id == config_id).first()
        if not config:
            raise ResourceNotFoundError(f"Integration {config_id} not found")
        config.is_active = True
        config.last_tested_at = datetime.utcnow()
        config.last_test_ok   = True
        db.flush()
        return config

    @staticmethod
    def deactivate(db: Session, config_id: int) -> IntegrationConfig:
        config = db.query(IntegrationConfig).filter(IntegrationConfig.id == config_id).first()
        if not config:
            raise ResourceNotFoundError(f"Integration {config_id} not found")
        config.is_active = False
        db.flush()
        return config

    @staticmethod
    def list_all(db: Session, active_only: bool = False) -> List[IntegrationConfig]:
        q = db.query(IntegrationConfig)
        if active_only:
            q = q.filter(IntegrationConfig.is_active == True)
        return q.all()

    @staticmethod
    def get(db: Session, config_id: int) -> IntegrationConfig:
        config = db.query(IntegrationConfig).filter(IntegrationConfig.id == config_id).first()
        if not config:
            raise ResourceNotFoundError(f"Integration {config_id} not found")
        return config


# ---------------------------------------------------------------------------
# Webhook Service
# ---------------------------------------------------------------------------

class WebhookService:

    @staticmethod
    def register(
        db: Session,
        integration_id: int,
        name: str,
        url: str,
        events: List[str],
        secret: Optional[str] = None,
        headers: Optional[Dict] = None,
        retry_count: int = 3,
        timeout_seconds: int = 30,
    ) -> WebhookRegistration:
        """Register a new outbound webhook."""
        # Verify integration exists
        config = db.query(IntegrationConfig).filter(IntegrationConfig.id == integration_id).first()
        if not config:
            raise ResourceNotFoundError(f"Integration {integration_id} not found")

        webhook = WebhookRegistration(
            integration_id=integration_id,
            name=name,
            url=url,
            secret=secret,
            events=events,
            headers=headers or {},
            retry_count=retry_count,
            timeout_seconds=timeout_seconds,
        )
        db.add(webhook)
        db.flush()
        logger.info(f"Webhook '{name}' registered for integration {integration_id}")
        return webhook

    @staticmethod
    def _sign_payload(secret: str, payload: str) -> str:
        """HMAC-SHA256 signature for payload verification."""
        return hmac.new(
            secret.encode(), payload.encode(), hashlib.sha256
        ).hexdigest()

    @staticmethod
    def dispatch(
        db: Session,
        event_type: str,
        payload: Dict[str, Any],
    ) -> List[WebhookDelivery]:
        """
        Find all active webhooks subscribed to event_type and
        create delivery records (actual HTTP calls would be queued
        to a background worker in production).
        """
        webhooks = db.query(WebhookRegistration).filter(
            WebhookRegistration.is_active == True
        ).all()

        deliveries = []
        for wh in webhooks:
            if event_type not in (wh.events or []):
                continue

            payload_str = json.dumps(payload)
            signature   = (
                WebhookService._sign_payload(wh.secret, payload_str)
                if wh.secret else None
            )

            delivery = WebhookDelivery(
                webhook_id=wh.id,
                event_type=event_type,
                payload=payload,
                # In production: HTTP POST would happen here
                # For now we record status as QUEUED
                success=False,
                status_code=None,
            )
            db.add(delivery)
            wh.last_triggered_at = datetime.utcnow()
            deliveries.append(delivery)

        db.flush()
        logger.info(f"Dispatched '{event_type}' to {len(deliveries)} webhooks")
        return deliveries

    @staticmethod
    def mark_delivered(
        db: Session,
        delivery_id: int,
        status_code: int,
        response_body: Optional[str] = None,
        duration_ms: Optional[int] = None,
        error: Optional[str] = None,
    ) -> WebhookDelivery:
        delivery = db.query(WebhookDelivery).filter(WebhookDelivery.id == delivery_id).first()
        if not delivery:
            raise ResourceNotFoundError(f"Delivery {delivery_id} not found")

        delivery.status_code   = status_code
        delivery.response_body = response_body
        delivery.duration_ms   = duration_ms
        delivery.error_message = error
        delivery.success       = 200 <= status_code < 300

        if not delivery.success:
            wh = db.query(WebhookRegistration).filter(
                WebhookRegistration.id == delivery.webhook_id
            ).first()
            if wh:
                wh.failure_count = (wh.failure_count or 0) + 1

        db.flush()
        return delivery


# ---------------------------------------------------------------------------
# Sync Job Service
# ---------------------------------------------------------------------------

class SyncJobService:

    VALID_JOB_TYPES = {
        "pull_prices", "push_orders", "reconcile_payments",
        "fetch_weather", "sync_inventory", "export_reports",
    }

    @staticmethod
    def create_job(
        db: Session,
        integration_id: int,
        job_type: str,
        triggered_by: Optional[int] = None,
    ) -> IntegrationSyncJob:
        if job_type not in SyncJobService.VALID_JOB_TYPES:
            raise ValidationError(f"Unknown job type: {job_type}")

        job = IntegrationSyncJob(
            integration_id=integration_id,
            job_type=job_type,
            status="QUEUED",
            triggered_by=triggered_by,
        )
        db.add(job)
        db.flush()
        logger.info(f"Sync job '{job_type}' queued for integration {integration_id}")
        return job

    @staticmethod
    def mark_running(db: Session, job_id: int) -> IntegrationSyncJob:
        job = db.query(IntegrationSyncJob).filter(IntegrationSyncJob.id == job_id).first()
        if not job:
            raise ResourceNotFoundError(f"Job {job_id} not found")
        job.status     = "RUNNING"
        job.started_at = datetime.utcnow()
        db.flush()
        return job

    @staticmethod
    def mark_complete(
        db: Session,
        job_id: int,
        records_synced: int,
        result_summary: Optional[Dict] = None,
    ) -> IntegrationSyncJob:
        job = db.query(IntegrationSyncJob).filter(IntegrationSyncJob.id == job_id).first()
        if not job:
            raise ResourceNotFoundError(f"Job {job_id} not found")
        job.status         = "COMPLETED"
        job.finished_at    = datetime.utcnow()
        job.records_synced = records_synced
        job.result_summary = result_summary
        db.flush()
        return job

    @staticmethod
    def mark_failed(db: Session, job_id: int, error: str) -> IntegrationSyncJob:
        job = db.query(IntegrationSyncJob).filter(IntegrationSyncJob.id == job_id).first()
        if not job:
            raise ResourceNotFoundError(f"Job {job_id} not found")
        job.status        = "FAILED"
        job.finished_at   = datetime.utcnow()
        job.error_message = error
        db.flush()
        return job


# ---------------------------------------------------------------------------
# Inbound External Event Service
# ---------------------------------------------------------------------------

class ExternalEventService:

    @staticmethod
    def receive(
        db: Session,
        integration_id: int,
        event_type: str,
        payload: Dict[str, Any],
        external_id: Optional[str] = None,
    ) -> ExternalEvent:
        event = ExternalEvent(
            integration_id=integration_id,
            event_type=event_type,
            payload=payload,
            external_id=external_id,
        )
        db.add(event)
        db.flush()
        logger.info(f"Received external event '{event_type}' from integration {integration_id}")
        return event

    @staticmethod
    def mark_processed(db: Session, event_id: int) -> ExternalEvent:
        event = db.query(ExternalEvent).filter(ExternalEvent.id == event_id).first()
        if not event:
            raise ResourceNotFoundError(f"External event {event_id} not found")
        event.processed    = True
        event.processed_at = datetime.utcnow()
        db.flush()
        return event

    @staticmethod
    def mark_failed(db: Session, event_id: int, error: str) -> ExternalEvent:
        event = db.query(ExternalEvent).filter(ExternalEvent.id == event_id).first()
        if not event:
            raise ResourceNotFoundError(f"External event {event_id} not found")
        event.error_message = error
        db.flush()
        return event

    @staticmethod
    def list_unprocessed(
        db: Session,
        integration_id: Optional[int] = None,
        limit: int = 100,
    ) -> List[ExternalEvent]:
        q = db.query(ExternalEvent).filter(ExternalEvent.processed == False)
        if integration_id:
            q = q.filter(ExternalEvent.integration_id == integration_id)
        return q.order_by(ExternalEvent.received_at).limit(limit).all()
