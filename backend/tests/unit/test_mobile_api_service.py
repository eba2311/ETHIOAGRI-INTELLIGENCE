"""
Mobile API Service Tests — Phase 12

Tests: API key creation, authentication, rate limiting,
device registration, and push notification queuing.
"""

import hashlib
import pytest
from datetime import datetime, timedelta

from app.models.mobile_api import APIKey, MobileDevice, PushNotification
from app.models.user import User
from app.services.mobile_api_service import APIKeyService, MobileDeviceService, _hash_key
from app.exceptions import (
    DuplicateRecordError,
    OperationNotAllowedError,
    ResourceNotFoundError,
    ValidationError,
)


# ==================== Fixtures ====================

@pytest.fixture
def test_user(db):
    user = User(
        email="apitest@example.com",
        username="apitest",
        hashed_password="hash",
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


# ==================== APIKeyService ====================

class TestAPIKeyCreate:
    def test_creates_key_successfully(self, db, test_user):
        result = APIKeyService.create_key(
            db, test_user.id, "Test Key", ["read:dashboard"]
        )
        db.commit()
        assert result["raw_key"].startswith("eai_")
        assert len(result["prefix"]) == 8
        assert result["key_id"] > 0

    def test_raw_key_not_stored_in_db(self, db, test_user):
        result = APIKeyService.create_key(
            db, test_user.id, "Test Key 2", ["read:reports"]
        )
        db.commit()
        raw = result["raw_key"]
        stored = db.query(APIKey).filter(APIKey.id == result["key_id"]).first()
        assert stored.key_hash != raw
        assert stored.key_hash == _hash_key(raw)

    def test_key_has_correct_scopes(self, db, test_user):
        scopes = ["read:dashboard", "read:inventory", "read:purchasing"]
        result = APIKeyService.create_key(db, test_user.id, "Scoped Key", scopes)
        db.commit()
        stored = db.query(APIKey).filter(APIKey.id == result["key_id"]).first()
        assert stored.scopes == scopes

    def test_key_with_expiry(self, db, test_user):
        result = APIKeyService.create_key(
            db, test_user.id, "Expiring Key", ["read:dashboard"], expires_days=30
        )
        db.commit()
        stored = db.query(APIKey).filter(APIKey.id == result["key_id"]).first()
        assert stored.expires_at is not None
        assert stored.expires_at > datetime.utcnow()

    def test_key_with_ip_whitelist(self, db, test_user):
        allowed = ["192.168.1.1", "10.0.0.5"]
        result = APIKeyService.create_key(
            db, test_user.id, "IP Key", ["read:dashboard"], allowed_ips=allowed
        )
        db.commit()
        stored = db.query(APIKey).filter(APIKey.id == result["key_id"]).first()
        assert stored.allowed_ips == allowed

    def test_rate_limits_set_correctly(self, db, test_user):
        result = APIKeyService.create_key(
            db, test_user.id, "RL Key", ["read:dashboard"], rate_limit_per_minute=30
        )
        db.commit()
        stored = db.query(APIKey).filter(APIKey.id == result["key_id"]).first()
        assert stored.rate_limit_per_minute == 30
        assert stored.rate_limit_per_hour == 30 * 60
        assert stored.rate_limit_per_day  == 30 * 60 * 24


class TestAPIKeyAuthenticate:
    def test_valid_key_authenticates(self, db, test_user):
        result = APIKeyService.create_key(db, test_user.id, "Auth Key", ["read:dashboard"])
        db.commit()
        raw = result["raw_key"]
        key = APIKeyService.authenticate(db, raw)
        assert key is not None
        assert key.owner_id == test_user.id

    def test_invalid_key_raises(self, db):
        with pytest.raises(ResourceNotFoundError):
            APIKeyService.authenticate(db, "eai_invalidkeyabcdefghijklmnopq")

    def test_expired_key_raises(self, db, test_user):
        result = APIKeyService.create_key(
            db, test_user.id, "Expired Key", ["read:dashboard"], expires_days=1
        )
        db.commit()
        stored = db.query(APIKey).filter(APIKey.id == result["key_id"]).first()
        # Back-date expiry
        stored.expires_at = datetime.utcnow() - timedelta(seconds=1)
        db.commit()

        with pytest.raises(OperationNotAllowedError):
            APIKeyService.authenticate(db, result["raw_key"])

    def test_ip_blocked_raises(self, db, test_user):
        result = APIKeyService.create_key(
            db, test_user.id, "IP Block Key", ["read:dashboard"], allowed_ips=["10.0.0.1"]
        )
        db.commit()
        with pytest.raises(OperationNotAllowedError):
            APIKeyService.authenticate(db, result["raw_key"], client_ip="192.168.1.100")

    def test_missing_scope_raises(self, db, test_user):
        result = APIKeyService.create_key(
            db, test_user.id, "Scope Key", ["read:dashboard"]
        )
        db.commit()
        with pytest.raises(OperationNotAllowedError):
            APIKeyService.authenticate(
                db, result["raw_key"], required_scope="write:inventory"
            )

    def test_last_used_updated(self, db, test_user):
        result = APIKeyService.create_key(db, test_user.id, "LU Key", ["read:dashboard"])
        db.commit()
        APIKeyService.authenticate(db, result["raw_key"])
        db.commit()
        stored = db.query(APIKey).filter(APIKey.id == result["key_id"]).first()
        assert stored.last_used_at is not None
        assert stored.requests_total == 1


class TestAPIKeyRotate:
    def test_rotation_invalidates_old_key(self, db, test_user):
        result = APIKeyService.create_key(db, test_user.id, "Rotate Me", ["read:dashboard"])
        db.commit()
        key_id  = result["key_id"]
        old_raw = result["raw_key"]

        APIKeyService.rotate_key(db, key_id, test_user.id)
        db.commit()

        old = db.query(APIKey).filter(APIKey.id == key_id).first()
        assert old.is_active is False

    def test_rotation_issues_new_working_key(self, db, test_user):
        result = APIKeyService.create_key(db, test_user.id, "Rotate Me 2", ["read:dashboard"])
        db.commit()
        new_result = APIKeyService.rotate_key(db, result["key_id"], test_user.id)
        db.commit()
        new_key = APIKeyService.authenticate(db, new_result["raw_key"])
        assert new_key is not None


class TestAPIKeyRevoke:
    def test_revoke_deactivates_key(self, db, test_user):
        result = APIKeyService.create_key(db, test_user.id, "Revoke Me", ["read:dashboard"])
        db.commit()
        APIKeyService.revoke_key(db, result["key_id"], test_user.id)
        db.commit()
        stored = db.query(APIKey).filter(APIKey.id == result["key_id"]).first()
        assert stored.is_active is False

    def test_revoked_key_fails_auth(self, db, test_user):
        result = APIKeyService.create_key(db, test_user.id, "Revoke Auth", ["read:dashboard"])
        db.commit()
        raw = result["raw_key"]
        APIKeyService.revoke_key(db, result["key_id"], test_user.id)
        db.commit()
        with pytest.raises(ResourceNotFoundError):
            APIKeyService.authenticate(db, raw)


# ==================== MobileDeviceService ====================

class TestMobileDeviceService:
    def test_register_ios_device(self, db, test_user):
        device = MobileDeviceService.register(
            db, test_user.id, "token_ios_123", "ios", "iPhone 15", "2.0", "17.0"
        )
        db.commit()
        assert device.id > 0
        assert device.platform == "ios"
        assert device.is_active is True

    def test_register_android_device(self, db, test_user):
        device = MobileDeviceService.register(
            db, test_user.id, "token_android_456", "android", "Pixel 8"
        )
        db.commit()
        assert device.platform == "android"

    def test_invalid_platform_raises(self, db, test_user):
        with pytest.raises(ValidationError):
            MobileDeviceService.register(db, test_user.id, "tok", "windows")

    def test_upsert_updates_existing_device(self, db, test_user):
        d1 = MobileDeviceService.register(
            db, test_user.id, "token_upsert", "ios", "Old Name"
        )
        db.commit()
        d2 = MobileDeviceService.register(
            db, test_user.id, "token_upsert", "ios", "New Name"
        )
        db.commit()
        assert d1.id == d2.id
        assert d2.device_name == "New Name"

    def test_deregister_marks_inactive(self, db, test_user):
        MobileDeviceService.register(db, test_user.id, "token_dereg", "android")
        db.commit()
        MobileDeviceService.deregister(db, "token_dereg", test_user.id)
        db.commit()
        d = db.query(MobileDevice).filter(MobileDevice.device_token == "token_dereg").first()
        assert d.is_active is False

    def test_update_preferences(self, db, test_user):
        d = MobileDeviceService.register(db, test_user.id, "tok_pref", "ios")
        db.commit()
        MobileDeviceService.update_preferences(
            db, d.id, test_user.id, {"notify_low_stock": False, "notify_new_po": True}
        )
        db.commit()
        d = db.query(MobileDevice).filter(MobileDevice.id == d.id).first()
        assert d.notify_low_stock is False
        assert d.notify_new_po is True

    def test_send_push_queues_notification(self, db, test_user):
        MobileDeviceService.register(db, test_user.id, "tok_push", "ios")
        db.commit()
        notifs = MobileDeviceService.send_push(
            db, test_user.id, "low_stock", "Low Stock Alert", "Teff is running low"
        )
        db.commit()
        assert len(notifs) == 1
        assert notifs[0].notification_type == "low_stock"
        assert notifs[0].status == "PENDING"

    def test_send_push_respects_preferences(self, db, test_user):
        d = MobileDeviceService.register(db, test_user.id, "tok_pref_push", "ios")
        db.commit()
        MobileDeviceService.update_preferences(
            db, d.id, test_user.id, {"notify_financial_alerts": False}
        )
        db.commit()
        notifs = MobileDeviceService.send_push(
            db, test_user.id, "financial_alert", "Budget Warning", "Over budget"
        )
        db.commit()
        assert len(notifs) == 0   # preference off → no notification
