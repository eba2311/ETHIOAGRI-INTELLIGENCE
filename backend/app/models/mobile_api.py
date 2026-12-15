"""
Mobile API & Access Control Models — Phase 12

API key management, rate limiting, mobile device registration,
push notification tokens, and access control audit.
"""

from sqlalchemy import (
    Column, String, Integer, ForeignKey, Boolean, Float,
    Text, DateTime, Date, JSON, BigInteger, Index
)
from sqlalchemy.orm import relationship
from datetime import datetime

from app.database.base import BaseModel


class APIKey(BaseModel):
    """API key for third-party and mobile access."""

    __tablename__ = "api_key"

    # Key details
    name        = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    key_hash    = Column(String(256), unique=True, nullable=False, index=True)
    key_prefix  = Column(String(10),  nullable=False)          # first 8 chars for display

    # Owner
    owner_id    = Column(Integer, ForeignKey("user.id", ondelete="CASCADE"), nullable=False)

    # Permissions (scopes)
    scopes      = Column(JSON, nullable=False, default=list)   # e.g. ["read:reports","read:inventory"]
    allowed_ips = Column(JSON, nullable=True)                  # whitelist, None = any

    # Rate limiting
    rate_limit_per_minute = Column(Integer, default=60,  nullable=False)
    rate_limit_per_hour   = Column(Integer, default=1000, nullable=False)
    rate_limit_per_day    = Column(Integer, default=10000, nullable=False)

    # Validity
    expires_at  = Column(DateTime, nullable=True)
    is_active   = Column(Boolean, default=True, nullable=False)
    last_used_at = Column(DateTime, nullable=True)

    # Usage counters (reset periodically by background job)
    requests_today  = Column(Integer, default=0, nullable=False)
    requests_hour   = Column(Integer, default=0, nullable=False)
    requests_total  = Column(BigInteger, default=0, nullable=False)

    # Relationships
    owner        = relationship("User", backref="api_keys")
    usage_logs   = relationship("APIKeyUsageLog", backref="api_key", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<APIKey(id={self.id}, prefix={self.key_prefix}, owner={self.owner_id})>"


class APIKeyUsageLog(BaseModel):
    """Detailed usage log per API key call."""

    __tablename__ = "api_key_usage_log"

    api_key_id  = Column(Integer, ForeignKey("api_key.id", ondelete="CASCADE"), nullable=False)
    endpoint    = Column(String(500), nullable=False)
    method      = Column(String(10),  nullable=False)
    status_code = Column(Integer,     nullable=False)
    response_ms = Column(Integer,     nullable=True)   # latency in ms
    ip_address  = Column(String(50),  nullable=True)
    user_agent  = Column(String(500), nullable=True)
    request_at  = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        Index("ix_api_key_usage_log_key_time", "api_key_id", "request_at"),
    )

    def __repr__(self) -> str:
        return f"<APIKeyUsageLog(key={self.api_key_id}, {self.method} {self.endpoint})>"


class MobileDevice(BaseModel):
    """Registered mobile devices for push notifications."""

    __tablename__ = "mobile_device"

    user_id      = Column(Integer, ForeignKey("user.id", ondelete="CASCADE"), nullable=False)
    device_token = Column(String(500), nullable=False)          # FCM / APNS token
    platform     = Column(String(20),  nullable=False)          # ios | android | web
    device_name  = Column(String(255), nullable=True)
    app_version  = Column(String(50),  nullable=True)
    os_version   = Column(String(50),  nullable=True)
    is_active    = Column(Boolean, default=True, nullable=False)
    last_seen_at = Column(DateTime, nullable=True)

    # Notification preferences
    notify_low_stock        = Column(Boolean, default=True, nullable=False)
    notify_expiration       = Column(Boolean, default=True, nullable=False)
    notify_new_po           = Column(Boolean, default=True, nullable=False)
    notify_forecast_alerts  = Column(Boolean, default=True, nullable=False)
    notify_financial_alerts = Column(Boolean, default=False, nullable=False)

    owner = relationship("User", backref="mobile_devices")

    def __repr__(self) -> str:
        return f"<MobileDevice(id={self.id}, platform={self.platform}, user={self.user_id})>"


class PushNotification(BaseModel):
    """Log of push notifications sent."""

    __tablename__ = "push_notification"

    device_id   = Column(Integer, ForeignKey("mobile_device.id", ondelete="CASCADE"), nullable=False)
    user_id     = Column(Integer, ForeignKey("user.id", ondelete="SET NULL"),  nullable=True)
    title       = Column(String(255), nullable=False)
    body        = Column(Text,        nullable=False)
    data        = Column(JSON,        nullable=True)   # extra payload
    notification_type = Column(String(50), nullable=False)  # low_stock | expiration | po | forecast | financial
    status      = Column(String(30),  nullable=False, default="PENDING")  # PENDING | SENT | FAILED | DELIVERED
    sent_at     = Column(DateTime,    nullable=True)
    delivered_at = Column(DateTime,   nullable=True)
    error_message = Column(Text,      nullable=True)

    device = relationship("MobileDevice", backref="notifications")

    def __repr__(self) -> str:
        return f"<PushNotification(id={self.id}, type={self.notification_type}, status={self.status})>"


class RateLimitBucket(BaseModel):
    """Sliding-window rate limit counters (per key or per IP)."""

    __tablename__ = "rate_limit_bucket"

    identifier  = Column(String(300), nullable=False, index=True)  # api_key:<id> or ip:<addr>
    window      = Column(String(20),  nullable=False)              # minute | hour | day
    count       = Column(Integer,     default=0, nullable=False)
    window_start = Column(DateTime,   nullable=False)
    expires_at  = Column(DateTime,    nullable=False, index=True)

    def __repr__(self) -> str:
        return f"<RateLimitBucket({self.identifier} {self.window} count={self.count})>"
