"""
Integration Service Tests — Phase 16

Tests: integration config CRUD, webhook registration/dispatch,
sync job lifecycle, and external event processing.
"""

import pytest

from app.models.integration import (
    ExternalEvent,
    IntegrationConfig,
    IntegrationSyncJob,
    WebhookDelivery,
    WebhookRegistration,
)
from app.models.user import User
from app.services.integration_service import (
    ExternalEventService,
    IntegrationConfigService,
    SyncJobService,
    WebhookService,
)
from app.exceptions import DuplicateRecordError, ResourceNotFoundError, ValidationError


# ==================== Fixtures ====================

@pytest.fixture
def test_user(db):
    u = User(email="int@test.com", username="int", hashed_password="x", is_active=True)
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


@pytest.fixture
def sendgrid_config(db, test_user):
    config = IntegrationConfigService.create(
        db,
        name="SendGrid Email",
        code="SENDGRID_01",
        integration_type="email",
        provider="sendgrid",
        credentials={"api_key": "SG.test_key"},
        created_by=test_user.id,
    )
    db.commit()
    return config


# ==================== IntegrationConfigService ====================

class TestIntegrationConfigService:
    def test_create_integration(self, db, test_user):
        config = IntegrationConfigService.create(
            db,
            name="Twilio SMS",
            code="TWILIO_01",
            integration_type="sms",
            provider="twilio",
            created_by=test_user.id,
        )
        db.commit()
        assert config.id > 0
        assert config.code == "TWILIO_01"
        assert config.is_active is False   # inactive by default

    def test_duplicate_code_raises(self, db, sendgrid_config):
        with pytest.raises(DuplicateRecordError):
            IntegrationConfigService.create(
                db,
                name="SendGrid Dupe",
                code="SENDGRID_01",
                integration_type="email",
                provider="sendgrid",
            )

    def test_invalid_type_raises(self, db):
        with pytest.raises(ValidationError):
            IntegrationConfigService.create(
                db, "X", "X01", "invalid_type", "sendgrid"
            )

    def test_invalid_provider_raises(self, db):
        with pytest.raises(ValidationError):
            IntegrationConfigService.create(
                db, "X", "X02", "email", "unknown_provider"
            )

    def test_activate_sets_active(self, db, sendgrid_config):
        IntegrationConfigService.activate(db, sendgrid_config.id)
        db.commit()
        stored = db.query(IntegrationConfig).filter(IntegrationConfig.id == sendgrid_config.id).first()
        assert stored.is_active is True
        assert stored.last_test_ok is True

    def test_deactivate_clears_active(self, db, sendgrid_config):
        IntegrationConfigService.activate(db, sendgrid_config.id)
        db.commit()
        IntegrationConfigService.deactivate(db, sendgrid_config.id)
        db.commit()
        stored = db.query(IntegrationConfig).filter(IntegrationConfig.id == sendgrid_config.id).first()
        assert stored.is_active is False

    def test_list_all_returns_all(self, db, sendgrid_config):
        configs = IntegrationConfigService.list_all(db)
        assert any(c.id == sendgrid_config.id for c in configs)

    def test_list_active_only(self, db, sendgrid_config):
        IntegrationConfigService.activate(db, sendgrid_config.id)
        db.commit()
        active = IntegrationConfigService.list_all(db, active_only=True)
        for c in active:
            assert c.is_active is True

    def test_get_existing(self, db, sendgrid_config):
        result = IntegrationConfigService.get(db, sendgrid_config.id)
        assert result.id == sendgrid_config.id

    def test_get_missing_raises(self, db):
        with pytest.raises(ResourceNotFoundError):
            IntegrationConfigService.get(db, 99999)


# ==================== WebhookService ====================

class TestWebhookService:
    @pytest.fixture
    def webhook(self, db, sendgrid_config):
        wh = WebhookService.register(
            db,
            integration_id=sendgrid_config.id,
            name="PO Webhook",
            url="https://example.com/hooks/po",
            events=["po.created", "po.completed"],
            secret="supersecret",
        )
        db.commit()
        return wh

    def test_register_webhook(self, db, sendgrid_config):
        wh = WebhookService.register(
            db, sendgrid_config.id, "Test WH", "https://example.com/wh",
            events=["stock.low"]
        )
        db.commit()
        assert wh.id > 0
        assert "stock.low" in wh.events

    def test_dispatch_creates_deliveries(self, db, webhook):
        deliveries = WebhookService.dispatch(
            db, "po.created", {"po_id": 1, "amount": 5000}
        )
        db.commit()
        assert len(deliveries) >= 1
        assert deliveries[0].event_type == "po.created"

    def test_dispatch_ignores_non_subscribed(self, db, webhook):
        # webhook is subscribed to po.* not stock.*
        deliveries = WebhookService.dispatch(
            db, "stock.low", {"stock_id": 5}
        )
        db.commit()
        assert len(deliveries) == 0

    def test_mark_delivered_success(self, db, webhook):
        deliveries = WebhookService.dispatch(
            db, "po.created", {"po_id": 2}
        )
        db.commit()
        d = deliveries[0]
        WebhookService.mark_delivered(db, d.id, status_code=200, duration_ms=42)
        db.commit()
        stored = db.query(WebhookDelivery).filter(WebhookDelivery.id == d.id).first()
        assert stored.success is True
        assert stored.duration_ms == 42

    def test_mark_delivered_failure_increments_count(self, db, webhook):
        before_count = webhook.failure_count or 0
        deliveries = WebhookService.dispatch(db, "po.created", {"po_id": 3})
        db.commit()
        WebhookService.mark_delivered(db, deliveries[0].id, status_code=500)
        db.commit()
        from app.models.integration import WebhookRegistration
        wh = db.query(WebhookRegistration).filter(WebhookRegistration.id == webhook.id).first()
        assert wh.failure_count == before_count + 1


# ==================== SyncJobService ====================

class TestSyncJobService:
    def test_create_job(self, db, sendgrid_config):
        job = SyncJobService.create_job(db, sendgrid_config.id, "pull_prices")
        db.commit()
        assert job.id > 0
        assert job.status == "QUEUED"

    def test_invalid_job_type_raises(self, db, sendgrid_config):
        with pytest.raises(ValidationError):
            SyncJobService.create_job(db, sendgrid_config.id, "invalid_job_type")

    def test_mark_running(self, db, sendgrid_config):
        job = SyncJobService.create_job(db, sendgrid_config.id, "fetch_weather")
        db.commit()
        SyncJobService.mark_running(db, job.id)
        db.commit()
        stored = db.query(IntegrationSyncJob).filter(IntegrationSyncJob.id == job.id).first()
        assert stored.status == "RUNNING"
        assert stored.started_at is not None

    def test_mark_complete(self, db, sendgrid_config):
        job = SyncJobService.create_job(db, sendgrid_config.id, "sync_inventory")
        db.commit()
        SyncJobService.mark_running(db, job.id)
        SyncJobService.mark_complete(db, job.id, records_synced=250, result_summary={"new": 50, "updated": 200})
        db.commit()
        stored = db.query(IntegrationSyncJob).filter(IntegrationSyncJob.id == job.id).first()
        assert stored.status == "COMPLETED"
        assert stored.records_synced == 250

    def test_mark_failed(self, db, sendgrid_config):
        job = SyncJobService.create_job(db, sendgrid_config.id, "push_orders")
        db.commit()
        SyncJobService.mark_failed(db, job.id, "Connection timeout")
        db.commit()
        stored = db.query(IntegrationSyncJob).filter(IntegrationSyncJob.id == job.id).first()
        assert stored.status == "FAILED"
        assert "timeout" in stored.error_message.lower()


# ==================== ExternalEventService ====================

class TestExternalEventService:
    def test_receive_event(self, db, sendgrid_config):
        event = ExternalEventService.receive(
            db,
            integration_id=sendgrid_config.id,
            event_type="payment.received",
            payload={"amount": 5000, "currency": "ETB"},
            external_id="PAY-EXT-001",
        )
        db.commit()
        assert event.id > 0
        assert event.processed is False

    def test_mark_processed(self, db, sendgrid_config):
        event = ExternalEventService.receive(
            db, sendgrid_config.id, "shipment.delivered", {"tracking": "TRK001"}
        )
        db.commit()
        ExternalEventService.mark_processed(db, event.id)
        db.commit()
        stored = db.query(ExternalEvent).filter(ExternalEvent.id == event.id).first()
        assert stored.processed is True
        assert stored.processed_at is not None

    def test_mark_failed(self, db, sendgrid_config):
        event = ExternalEventService.receive(
            db, sendgrid_config.id, "price.updated", {"commodity": "teff"}
        )
        db.commit()
        ExternalEventService.mark_failed(db, event.id, "Schema validation error")
        db.commit()
        stored = db.query(ExternalEvent).filter(ExternalEvent.id == event.id).first()
        assert "validation" in stored.error_message.lower()

    def test_list_unprocessed(self, db, sendgrid_config):
        for i in range(5):
            ExternalEventService.receive(
                db, sendgrid_config.id, f"event.type_{i}", {"i": i}
            )
        db.commit()
        events = ExternalEventService.list_unprocessed(db, sendgrid_config.id)
        assert len(events) >= 5
        for e in events:
            assert e.processed is False

    def test_missing_event_raises(self, db):
        with pytest.raises(ResourceNotFoundError):
            ExternalEventService.mark_processed(db, 99999)
