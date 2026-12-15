"""
Production hardening tests — Phase 17.

These tests deliberately avoid external services: the cache is exercised in
memory mode, HTTP checks use the shared in-memory test client, and the push
delivery task is run with a stubbed Expo endpoint.
"""

from datetime import datetime

import pytest

from app.cache.redis_cache import RedisCache
from app.services.mobile_api_service import MobileDeviceService


def _memory_cache() -> RedisCache:
    """Construct a cache that is forced into memory mode (no Redis probe)."""
    cache = RedisCache(url="redis://127.0.0.1:1/0", default_ttl=60)
    cache._initialized = True
    cache._client = None
    cache._backend = "memory"
    return cache


class TestCacheFallback:
    def test_set_get_roundtrip(self):
        cache = _memory_cache()
        assert cache.set("greeting", {"hello": "world"}, ttl=30) is True
        assert cache.get("greeting") == {"hello": "world"}
        assert cache.backend == "memory"

    def test_get_missing_returns_none(self):
        assert _memory_cache().get("missing") is None

    def test_exists_and_delete(self):
        cache = _memory_cache()
        cache.set("a", 1)
        cache.set("b", 2)
        assert cache.exists("a") is True
        assert cache.delete("a", "missing") == 1
        assert cache.exists("a") is False

    def test_delete_pattern(self):
        cache = _memory_cache()
        cache.set("forecasts:all:30", [1, 2, 3])
        cache.set("forecasts:all:60", [4])
        cache.set("unrelated", True)
        assert cache.delete_pattern("forecasts:all:*") == 2
        assert cache.exists("unrelated") is True

    def test_incr_counter(self):
        cache = _memory_cache()
        assert cache.incr("hits", ttl=60) == 1
        assert cache.incr("hits", amount=2) == 3
        assert cache.get("hits") == 3

    def test_stats_reports_backend(self):
        cache = _memory_cache()
        cache.set("x", "y")
        stats = cache.stats()
        assert stats["backend"] == "memory"
        assert stats["memory_keys"] == 1


class TestHealthAndSecurityHeaders:
    def test_liveness_probe(self, client):
        response = client.get("/health/live")
        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "alive"
        assert "version" in body

    def test_security_headers_present(self, client):
        response = client.get("/health/live")
        assert response.headers["X-Content-Type-Options"] == "nosniff"
        assert response.headers["X-Frame-Options"] == "DENY"
        assert response.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"
        assert "Permissions-Policy" in response.headers


class TestPushDeliveryTask:
    def test_pending_notifications_are_sent(self, db, engine, create_test_user, monkeypatch):
        pytest.importorskip("celery")
        from sqlalchemy.orm import sessionmaker

        from app.models.mobile_api import PushNotification
        from app.workers import tasks as worker_tasks

        user = create_test_user()
        device = MobileDeviceService.register(
            db,
            user_id=user.id,
            device_token="ExponentPushToken[unit-test-token]",
            platform="android",
            device_name="Test Device",
        )
        MobileDeviceService.send_push(
            db,
            user_id=user.id,
            notification_type="low_stock",
            title="Low stock",
            body="Fertilizer NPS is below reorder level",
            data={"stock_id": 1},
        )
        db.commit()

        WorkerSession = sessionmaker(bind=engine)
        worker_db = WorkerSession()
        monkeypatch.setattr(worker_tasks, "_db_session", lambda: worker_db)

        class FakeResponse:
            def raise_for_status(self):
                return None

            def json(self):
                return {"data": [{"status": "ok", "id": "receipt-1"}]}

        monkeypatch.setattr("requests.post", lambda *a, **k: FakeResponse())

        result = worker_tasks.deliver_push_notifications.run(batch_size=10)
        assert result["sent"] == 1
        assert result["failed"] == 0

        verify_db = WorkerSession()
        try:
            notif = verify_db.query(PushNotification).first()
            assert notif is not None
            assert notif.status == "SENT"
            assert isinstance(notif.sent_at, datetime)
        finally:
            verify_db.close()
