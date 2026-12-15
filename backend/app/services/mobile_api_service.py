"""
Mobile API & Access Control Service — Phase 12

API key lifecycle, rate limiting, device registration,
push notifications, and IP-based access control.
"""

import hashlib
import hmac
import logging
import secrets
import string
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from sqlalchemy import and_
from sqlalchemy.orm import Session

from app.exceptions import (
    DuplicateRecordError,
    OperationNotAllowedError,
    ResourceNotFoundError,
    ValidationError,
)
from app.models.mobile_api import (
    APIKey,
    APIKeyUsageLog,
    MobileDevice,
    PushNotification,
    RateLimitBucket,
)

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

_ALPHABET = string.ascii_letters + string.digits


def _generate_raw_key(length: int = 48) -> str:
    """Generate a cryptographically-secure API key string."""
    return "eai_" + "".join(secrets.choice(_ALPHABET) for _ in range(length))


def _hash_key(raw_key: str) -> str:
    """SHA-256 hash of the raw key stored in DB."""
    return hashlib.sha256(raw_key.encode()).hexdigest()


# ---------------------------------------------------------------------------
# API Key Service
# ---------------------------------------------------------------------------

class APIKeyService:
    """Create, validate, rotate, and revoke API keys."""

    # ------------------------------------------------------------------
    # Create
    # ------------------------------------------------------------------
    @staticmethod
    def create_key(
        db: Session,
        owner_id: int,
        name: str,
        scopes: List[str],
        description: Optional[str] = None,
        allowed_ips: Optional[List[str]] = None,
        rate_limit_per_minute: int = 60,
        expires_days: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Create a new API key.

        Returns the raw key *once* — it is never stored in plaintext.
        """
        logger.info(f"Creating API key '{name}' for user {owner_id}")

        raw_key   = _generate_raw_key()
        key_hash  = _hash_key(raw_key)
        key_prefix = raw_key[:8]

        # Duplicate check by hash
        existing = db.query(APIKey).filter(APIKey.key_hash == key_hash).first()
        if existing:
            raise DuplicateRecordError("Key collision; please try again")

        expires_at = (
            datetime.utcnow() + timedelta(days=expires_days)
            if expires_days else None
        )

        api_key = APIKey(
            name=name,
            description=description,
            key_hash=key_hash,
            key_prefix=key_prefix,
            owner_id=owner_id,
            scopes=scopes,
            allowed_ips=allowed_ips,
            rate_limit_per_minute=rate_limit_per_minute,
            rate_limit_per_hour=rate_limit_per_minute * 60,
            rate_limit_per_day=rate_limit_per_minute * 60 * 24,
            expires_at=expires_at,
        )
        db.add(api_key)
        db.flush()

        logger.info(f"API key {api_key.id} created (prefix={key_prefix})")
        return {"key_id": api_key.id, "raw_key": raw_key, "prefix": key_prefix}

    # ------------------------------------------------------------------
    # Validate / Authenticate
    # ------------------------------------------------------------------
    @staticmethod
    def authenticate(
        db: Session,
        raw_key: str,
        required_scope: Optional[str] = None,
        client_ip: Optional[str] = None,
    ) -> APIKey:
        """
        Validate a raw API key and return the matching APIKey record.

        Raises:
            ResourceNotFoundError: key not found or inactive
            OperationNotAllowedError: expired, IP blocked, or scope missing
        """
        key_hash = _hash_key(raw_key)
        api_key  = db.query(APIKey).filter(
            APIKey.key_hash == key_hash,
            APIKey.is_active == True,
        ).first()

        if not api_key:
            raise ResourceNotFoundError("Invalid API key")

        # Expiry check
        if api_key.expires_at and api_key.expires_at < datetime.utcnow():
            raise OperationNotAllowedError("API key has expired")

        # IP whitelist
        if api_key.allowed_ips and client_ip not in api_key.allowed_ips:
            raise OperationNotAllowedError(f"IP {client_ip} is not whitelisted for this key")

        # Scope check
        if required_scope and required_scope not in (api_key.scopes or []):
            raise OperationNotAllowedError(f"Key missing required scope: {required_scope}")

        # Update last-used timestamp
        api_key.last_used_at = datetime.utcnow()
        api_key.requests_total = (api_key.requests_total or 0) + 1

        return api_key

    # ------------------------------------------------------------------
    # Rate limiting
    # ------------------------------------------------------------------
    @staticmethod
    def check_rate_limit(db: Session, api_key: APIKey, window: str = "minute") -> bool:
        """
        Check if the key is within rate limits for the given window.

        Returns True if allowed, False if rate-limited.
        """
        now = datetime.utcnow()
        if window == "minute":
            window_start = now.replace(second=0, microsecond=0)
            limit = api_key.rate_limit_per_minute
        elif window == "hour":
            window_start = now.replace(minute=0, second=0, microsecond=0)
            limit = api_key.rate_limit_per_hour
        else:  # day
            window_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
            limit = api_key.rate_limit_per_day

        identifier = f"api_key:{api_key.id}"
        bucket = db.query(RateLimitBucket).filter(
            RateLimitBucket.identifier == identifier,
            RateLimitBucket.window == window,
            RateLimitBucket.window_start == window_start,
        ).first()

        if not bucket:
            bucket = RateLimitBucket(
                identifier=identifier,
                window=window,
                count=0,
                window_start=window_start,
                expires_at=window_start + timedelta(minutes=1 if window == "minute" else 60 if window == "hour" else 1440),
            )
            db.add(bucket)

        bucket.count += 1
        if bucket.count > limit:
            return False
        return True

    # ------------------------------------------------------------------
    # Log usage
    # ------------------------------------------------------------------
    @staticmethod
    def log_usage(
        db: Session,
        api_key_id: int,
        endpoint: str,
        method: str,
        status_code: int,
        response_ms: Optional[int] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> None:
        """Persist a usage log entry."""
        log = APIKeyUsageLog(
            api_key_id=api_key_id,
            endpoint=endpoint,
            method=method,
            status_code=status_code,
            response_ms=response_ms,
            ip_address=ip_address,
            user_agent=user_agent,
        )
        db.add(log)

    # ------------------------------------------------------------------
    # Rotate
    # ------------------------------------------------------------------
    @staticmethod
    def rotate_key(db: Session, key_id: int, owner_id: int) -> Dict[str, Any]:
        """Invalidate old key and issue a new one with the same settings."""
        old_key = db.query(APIKey).filter(
            APIKey.id == key_id,
            APIKey.owner_id == owner_id,
        ).first()
        if not old_key:
            raise ResourceNotFoundError(f"API key {key_id} not found")

        old_key.is_active = False

        raw_key   = _generate_raw_key()
        key_hash  = _hash_key(raw_key)
        new_key = APIKey(
            name=old_key.name + " (rotated)",
            description=old_key.description,
            key_hash=key_hash,
            key_prefix=raw_key[:8],
            owner_id=old_key.owner_id,
            scopes=old_key.scopes,
            allowed_ips=old_key.allowed_ips,
            rate_limit_per_minute=old_key.rate_limit_per_minute,
            rate_limit_per_hour=old_key.rate_limit_per_hour,
            rate_limit_per_day=old_key.rate_limit_per_day,
            expires_at=old_key.expires_at,
        )
        db.add(new_key)
        db.flush()
        return {"key_id": new_key.id, "raw_key": raw_key, "prefix": new_key.key_prefix}

    # ------------------------------------------------------------------
    # Revoke
    # ------------------------------------------------------------------
    @staticmethod
    def revoke_key(db: Session, key_id: int, owner_id: int) -> None:
        """Soft-revoke an API key."""
        key = db.query(APIKey).filter(
            APIKey.id == key_id,
            APIKey.owner_id == owner_id,
        ).first()
        if not key:
            raise ResourceNotFoundError(f"API key {key_id} not found")
        key.is_active = False

    # ------------------------------------------------------------------
    # List
    # ------------------------------------------------------------------
    @staticmethod
    def list_keys(db: Session, owner_id: int) -> List[APIKey]:
        """Return all keys owned by a user (sensitive hash not exposed)."""
        return db.query(APIKey).filter(APIKey.owner_id == owner_id).all()


# ---------------------------------------------------------------------------
# Device Service
# ---------------------------------------------------------------------------

class MobileDeviceService:
    """Register and manage mobile devices for push notifications."""

    @staticmethod
    def register(
        db: Session,
        user_id: int,
        device_token: str,
        platform: str,
        device_name: Optional[str] = None,
        app_version: Optional[str] = None,
        os_version: Optional[str] = None,
    ) -> MobileDevice:
        """Register or update a device token."""
        if platform not in ("ios", "android", "web"):
            raise ValidationError(f"Unknown platform: {platform}")

        # Upsert by token
        device = db.query(MobileDevice).filter(
            MobileDevice.device_token == device_token
        ).first()

        if device:
            device.user_id     = user_id
            device.platform    = platform
            device.device_name = device_name or device.device_name
            device.app_version = app_version or device.app_version
            device.os_version  = os_version  or device.os_version
            device.is_active   = True
            device.last_seen_at = datetime.utcnow()
        else:
            device = MobileDevice(
                user_id=user_id,
                device_token=device_token,
                platform=platform,
                device_name=device_name,
                app_version=app_version,
                os_version=os_version,
                last_seen_at=datetime.utcnow(),
            )
            db.add(device)

        db.flush()
        return device

    @staticmethod
    def deregister(db: Session, device_token: str, user_id: int) -> None:
        """Mark device as inactive (deregister)."""
        device = db.query(MobileDevice).filter(
            MobileDevice.device_token == device_token,
            MobileDevice.user_id == user_id,
        ).first()
        if not device:
            raise ResourceNotFoundError("Device not found")
        device.is_active = False

    @staticmethod
    def update_preferences(
        db: Session,
        device_id: int,
        user_id: int,
        preferences: Dict[str, bool],
    ) -> MobileDevice:
        """Update notification preferences for a device."""
        device = db.query(MobileDevice).filter(
            MobileDevice.id == device_id,
            MobileDevice.user_id == user_id,
        ).first()
        if not device:
            raise ResourceNotFoundError("Device not found")

        allowed = {
            "notify_low_stock", "notify_expiration",
            "notify_new_po", "notify_forecast_alerts",
            "notify_financial_alerts",
        }
        for key, value in preferences.items():
            if key in allowed:
                setattr(device, key, bool(value))

        db.flush()
        return device

    @staticmethod
    def send_push(
        db: Session,
        user_id: int,
        notification_type: str,
        title: str,
        body: str,
        data: Optional[Dict] = None,
    ) -> List[PushNotification]:
        """
        Queue push notifications for all active devices of a user.

        In production this would enqueue to a task queue (Celery/RQ)
        which then calls FCM/APNS. Here we persist the record.
        """
        devices = db.query(MobileDevice).filter(
            MobileDevice.user_id == user_id,
            MobileDevice.is_active == True,
        ).all()

        sent = []
        for device in devices:
            # Check per-device preference
            pref_map = {
                "low_stock":        device.notify_low_stock,
                "expiration":       device.notify_expiration,
                "new_po":           device.notify_new_po,
                "forecast_alert":   device.notify_forecast_alerts,
                "financial_alert":  device.notify_financial_alerts,
            }
            if not pref_map.get(notification_type, True):
                continue

            notif = PushNotification(
                device_id=device.id,
                user_id=user_id,
                title=title,
                body=body,
                data=data or {},
                notification_type=notification_type,
                status="PENDING",
            )
            db.add(notif)
            sent.append(notif)

        db.flush()
        logger.info(f"Queued {len(sent)} push notifications for user {user_id} ({notification_type})")
        return sent
