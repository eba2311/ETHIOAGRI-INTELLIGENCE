"""
External Integration Models — Phase 16

Webhook registrations, integration configs, sync jobs,
and external event log.
"""

from sqlalchemy import (
    Column, String, Integer, ForeignKey, Boolean, Float,
    Text, DateTime, JSON, Index
)
from sqlalchemy.orm import relationship
from datetime import datetime

from app.database.base import BaseModel


class IntegrationConfig(BaseModel):
    """Configuration for an external system integration."""

    __tablename__ = "integration_config"

    name           = Column(String(255), nullable=False)
    code           = Column(String(50),  unique=True, nullable=False, index=True)
    integration_type = Column(String(50), nullable=False)  # bank | accounting | payment | logistics | weather | email | sms
    provider       = Column(String(100), nullable=False)   # sendgrid | twilio | stripe | mpesa | dhl | ups | openweathermap
    description    = Column(Text,        nullable=True)

    # Credentials stored as encrypted JSON
    credentials    = Column(JSON,  nullable=True)   # {api_key, secret, base_url, ...} — encrypt at rest
    settings       = Column(JSON,  nullable=True)   # provider-specific settings

    is_active      = Column(Boolean, default=False, nullable=False)
    last_tested_at = Column(DateTime, nullable=True)
    last_test_ok   = Column(Boolean,  nullable=True)
    created_by     = Column(Integer, ForeignKey("user.id", ondelete="SET NULL"), nullable=True)

    webhooks       = relationship("WebhookRegistration", backref="integration", cascade="all, delete-orphan")
    sync_jobs      = relationship("IntegrationSyncJob",  backref="integration", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<IntegrationConfig(code={self.code}, type={self.integration_type}, active={self.is_active})>"


class WebhookRegistration(BaseModel):
    """Outbound webhook: we POST to this URL on certain events."""

    __tablename__ = "webhook_registration"

    integration_id = Column(Integer, ForeignKey("integration_config.id", ondelete="CASCADE"), nullable=False)
    name           = Column(String(255), nullable=False)
    url            = Column(String(500), nullable=False)
    secret         = Column(String(256), nullable=True)   # HMAC signing secret
    events         = Column(JSON, nullable=False)         # ["po.created","stock.low","forecast.updated"]
    headers        = Column(JSON, nullable=True)          # extra headers to send
    is_active      = Column(Boolean, default=True, nullable=False)
    retry_count    = Column(Integer, default=3, nullable=False)
    timeout_seconds = Column(Integer, default=30, nullable=False)
    last_triggered_at = Column(DateTime, nullable=True)
    failure_count   = Column(Integer, default=0, nullable=False)

    deliveries      = relationship("WebhookDelivery", backref="webhook", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<WebhookRegistration(id={self.id}, url={self.url[:40]}...)>"


class WebhookDelivery(BaseModel):
    """Log of each webhook delivery attempt."""

    __tablename__ = "webhook_delivery"

    webhook_id    = Column(Integer, ForeignKey("webhook_registration.id", ondelete="CASCADE"), nullable=False)
    event_type    = Column(String(100), nullable=False)
    payload       = Column(JSON,        nullable=False)
    status_code   = Column(Integer,     nullable=True)
    response_body = Column(Text,        nullable=True)
    duration_ms   = Column(Integer,     nullable=True)
    attempt_number = Column(Integer, default=1, nullable=False)
    success        = Column(Boolean, default=False, nullable=False)
    error_message  = Column(Text,        nullable=True)
    delivered_at   = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        Index("ix_webhook_delivery_webhook_time", "webhook_id", "delivered_at"),
    )

    def __repr__(self) -> str:
        return f"<WebhookDelivery(webhook={self.webhook_id}, event={self.event_type}, ok={self.success})>"


class IntegrationSyncJob(BaseModel):
    """Background sync job between EthioAgri and an external system."""

    __tablename__ = "integration_sync_job"

    integration_id = Column(Integer, ForeignKey("integration_config.id", ondelete="CASCADE"), nullable=False)
    job_type       = Column(String(100), nullable=False)   # pull_prices | push_orders | reconcile_payments | fetch_weather
    status         = Column(String(30),  nullable=False, default="QUEUED")
    started_at     = Column(DateTime,    nullable=True)
    finished_at    = Column(DateTime,    nullable=True)
    records_synced = Column(Integer,     nullable=True)
    error_message  = Column(Text,        nullable=True)
    result_summary = Column(JSON,        nullable=True)
    triggered_by   = Column(Integer, ForeignKey("user.id", ondelete="SET NULL"), nullable=True)

    def __repr__(self) -> str:
        return f"<IntegrationSyncJob(id={self.id}, type={self.job_type}, status={self.status})>"


class ExternalEvent(BaseModel):
    """Inbound event received from an external system (webhook or poll)."""

    __tablename__ = "external_event"

    integration_id = Column(Integer, ForeignKey("integration_config.id", ondelete="CASCADE"), nullable=False)
    event_type     = Column(String(100), nullable=False)
    external_id    = Column(String(255), nullable=True)   # ID in external system
    payload        = Column(JSON,        nullable=False)
    processed      = Column(Boolean, default=False, nullable=False)
    processed_at   = Column(DateTime,    nullable=True)
    error_message  = Column(Text,        nullable=True)
    received_at    = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        Index("ix_external_event_integration_time", "integration_id", "received_at"),
    )

    def __repr__(self) -> str:
        return f"<ExternalEvent(type={self.event_type}, processed={self.processed})>"
