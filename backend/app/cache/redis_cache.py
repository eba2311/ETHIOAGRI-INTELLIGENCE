"""
Redis-backed cache with graceful in-memory fallback.

The application must remain functional when Redis is unavailable (e.g. during
local development or a transient outage), so every operation degrades to a
process-local dictionary instead of raising.
"""

from __future__ import annotations

import hashlib
import json
import threading
import time
from functools import wraps
from typing import Any, Callable, Dict, Iterable, Optional, Tuple

from app.config import settings
from app.logging_config import get_logger

logger = get_logger(__name__)


class RedisCache:
    """Small cache facade over Redis with an in-memory fallback."""

    def __init__(self, url: Optional[str] = None, default_ttl: Optional[int] = None):
        self.url = url or settings.redis_url
        self.default_ttl = default_ttl or settings.redis_cache_expiration
        self._client = None
        self._memory: Dict[str, Tuple[str, Optional[float]]] = {}
        self._lock = threading.Lock()
        self._initialized = False
        self._backend = "memory"

    # ------------------------------------------------------------------ setup

    def _initialize(self) -> None:
        if self._initialized:
            return
        with self._lock:
            if self._initialized:
                return
            self._initialized = True
            try:
                import redis  # type: ignore

                client = redis.Redis.from_url(
                    self.url,
                    decode_responses=True,
                    socket_connect_timeout=2,
                    socket_timeout=2,
                    health_check_interval=30,
                )
                client.ping()
                self._client = client
                self._backend = "redis"
                logger.info("Cache backend: Redis (%s)", self.url)
            except Exception as exc:  # pragma: no cover - depends on environment
                self._client = None
                self._backend = "memory"
                logger.warning("Redis unavailable (%s); using in-memory cache", exc)

    @property
    def backend(self) -> str:
        self._initialize()
        return self._backend

    # --------------------------------------------------------------- helpers

    @staticmethod
    def _serialize(value: Any) -> str:
        if isinstance(value, (str, bytes)):
            return value.decode() if isinstance(value, bytes) else value
        return json.dumps(value, default=str, separators=(",", ":"))

    @staticmethod
    def _deserialize(value: Optional[str]) -> Any:
        if value is None:
            return None
        try:
            return json.loads(value)
        except (TypeError, ValueError):
            return value

    def _memory_get(self, key: str) -> Optional[str]:
        with self._lock:
            item = self._memory.get(key)
            if item is None:
                return None
            value, expires_at = item
            if expires_at is not None and time.time() >= expires_at:
                self._memory.pop(key, None)
                return None
            return value

    def _memory_set(self, key: str, value: str, ttl: Optional[int]) -> None:
        expires_at = time.time() + ttl if ttl and ttl > 0 else None
        with self._lock:
            self._memory[key] = (value, expires_at)

    # ------------------------------------------------------------ operations

    def ping(self) -> bool:
        self._initialize()
        if self._client is not None:
            try:
                return bool(self._client.ping())
            except Exception:
                self._client = None
                self._backend = "memory"
        return True

    @staticmethod
    def _track_lookup(found: bool) -> None:
        try:
            from app.monitoring import metrics

            metrics.cache_hit() if found else metrics.cache_miss()
        except Exception:  # pragma: no cover - metrics are optional
            pass

    def get(self, key: str) -> Optional[Any]:
        self._initialize()
        if self._client is not None:
            try:
                raw = self._client.get(key)
                self._track_lookup(raw is not None)
                return self._deserialize(raw)
            except Exception as exc:
                logger.warning("Cache get failed (%s); falling back", exc)
                self._client = None
                self._backend = "memory"
        value = self._memory_get(key)
        self._track_lookup(value is not None)
        return self._deserialize(value)

    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        self._initialize()
        payload = self._serialize(value)
        ttl = self.default_ttl if ttl is None else ttl
        if self._client is not None:
            try:
                if ttl and ttl > 0:
                    return bool(self._client.setex(key, ttl, payload))
                return bool(self._client.set(key, payload))
            except Exception as exc:
                logger.warning("Cache set failed (%s); falling back", exc)
                self._client = None
                self._backend = "memory"
        self._memory_set(key, payload, ttl)
        return True

    def get_json(self, key: str, default: Any = None) -> Any:
        value = self.get(key)
        return default if value is None else value

    def set_json(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        return self.set(key, value, ttl)

    def delete(self, *keys: str) -> int:
        self._initialize()
        deleted = 0
        if self._client is not None:
            try:
                if keys:
                    deleted = int(self._client.delete(*keys))
            except Exception as exc:
                logger.warning("Cache delete failed (%s)", exc)
                self._client = None
                self._backend = "memory"
                deleted = 0
        with self._lock:
            for key in keys:
                if self._memory.pop(key, None) is not None:
                    deleted += 1
        return deleted

    def delete_pattern(self, pattern: str) -> int:
        self._initialize()
        deleted = 0
        if self._client is not None:
            try:
                for key in self._client.scan_iter(match=pattern, count=500):
                    deleted += int(self._client.delete(key))
            except Exception as exc:
                logger.warning("Cache pattern delete failed (%s)", exc)
                self._client = None
                self._backend = "memory"
                deleted = 0
        if "*" in pattern:
            import fnmatch

            with self._lock:
                for key in list(self._memory.keys()):
                    if fnmatch.fnmatch(key, pattern):
                        self._memory.pop(key, None)
                        deleted += 1
        return deleted

    def exists(self, key: str) -> bool:
        self._initialize()
        if self._client is not None:
            try:
                return bool(self._client.exists(key))
            except Exception:
                self._client = None
                self._backend = "memory"
        return self._memory_get(key) is not None

    def incr(self, key: str, amount: int = 1, ttl: Optional[int] = None) -> int:
        self._initialize()
        if self._client is not None:
            try:
                value = int(self._client.incrby(key, amount))
                if ttl and value == amount:
                    self._client.expire(key, ttl)
                return value
            except Exception as exc:
                logger.warning("Cache incr failed (%s); falling back", exc)
                self._client = None
                self._backend = "memory"

        raw = self._memory_get(key)
        value = (int(raw) if raw is not None else 0) + amount
        self._memory_set(key, str(value), ttl)
        return value

    def ttl(self, key: str) -> int:
        self._initialize()
        if self._client is not None:
            try:
                return int(self._client.ttl(key))
            except Exception:
                self._client = None
                self._backend = "memory"
        item = self._memory.get(key)
        if not item or item[1] is None:
            return -1
        remaining = int(item[1] - time.time())
        return remaining if remaining > 0 else -2

    def flush(self, prefix: Optional[str] = None) -> None:
        self._initialize()
        if self._client is not None:
            try:
                if prefix:
                    self.delete_pattern(f"{prefix}*")
                else:
                    self._client.flushdb()
            except Exception as exc:
                logger.warning("Cache flush failed (%s)", exc)
        with self._lock:
            if prefix:
                for key in list(self._memory.keys()):
                    if key.startswith(prefix):
                        self._memory.pop(key, None)
            else:
                self._memory.clear()

    def stats(self) -> Dict[str, Any]:
        self._initialize()
        return {
            "backend": self._backend,
            "url": self.url,
            "memory_keys": len(self._memory),
            "default_ttl": self.default_ttl,
        }


cache = RedisCache()


def get_cache() -> RedisCache:
    """FastAPI dependency / accessor for the shared cache instance."""
    return cache


def _make_key(prefix: str, func: Callable, args: Iterable[Any], kwargs: Dict[str, Any]) -> str:
    def _stringify(value: Any) -> str:
        if isinstance(value, (str, int, float, bool)) or value is None:
            return repr(value)
        # Database sessions, models, etc. are not stable across requests —
        # use their identity but keep the key short via a hash.
        return f"{type(value).__name__}:{id(value)}"

    parts = [_stringify(a) for a in args]
    parts += [f"{k}={_stringify(v)}" for k, v in sorted(kwargs.items())]
    digest = hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()[:24]
    return f"{prefix}:{func.__module__}.{func.__name__}:{digest}"


def cached(ttl: Optional[int] = None, prefix: str = "ethioagri", skip_args: int = 0):
    """
    Cache the result of a function for ``ttl`` seconds.

    Args:
        ttl: Time-to-live in seconds (defaults to ``settings.redis_cache_expiration``).
        prefix: Key namespace.
        skip_args: Number of leading positional arguments to omit from the key
            (e.g. a SQLAlchemy session passed as the first argument).
    """

    def decorator(func: Callable):
        @wraps(func)
        def wrapper(*args, **kwargs):
            if settings.is_testing:
                return func(*args, **kwargs)
            key = _make_key(prefix, func, args[skip_args:], kwargs)
            hit = cache.get(key)
            if hit is not None:
                return hit
            result = func(*args, **kwargs)
            try:
                cache.set(key, result, ttl)
            except Exception as exc:  # pragma: no cover
                logger.debug("Unable to cache result for %s: %s", func.__name__, exc)
            return result

        wrapper.cache_key = lambda *a, **kw: _make_key(prefix, func, a[skip_args:], kw)  # type: ignore
        wrapper.invalidate = lambda *a, **kw: cache.delete(wrapper.cache_key(*a, **kw))  # type: ignore
        return wrapper

    return decorator
