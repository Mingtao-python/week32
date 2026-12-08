from __future__ import annotations

import time
from typing import Callable

try:
    import redis
except ImportError:
    redis = None


class ResilientCache:
    def __init__(self, ttl: float = 30.0, redis_url: str | None = None):
        self.ttl = ttl
        self.memory: dict[str, tuple[object, float]] = {}
        self.redis_available = False
        self.client = None
        if redis_url and redis is not None:
            try:
                self.client = redis.from_url(redis_url, socket_connect_timeout=0.05)
                self.client.ping()
                self.redis_available = True
            except Exception:
                self.redis_available = False

    def get(self, key: str):
        if self.redis_available:
            try:
                raw = self.client.get(key)
                if raw is not None:
                    return raw.decode("utf-8")
            except Exception:
                self.redis_available = False
        entry = self.memory.get(key)
        if entry is None:
            return None
        value, expires_at = entry
        if time.monotonic() >= expires_at:
            del self.memory[key]
            return None
        return value

    def set(self, key: str, value: object) -> None:
        if self.redis_available:
            try:
                self.client.set(key, str(value), ex=max(1, int(self.ttl)))
            except Exception:
                self.redis_available = False
        self.memory[key] = (value, time.monotonic() + self.ttl)

    def invalidate(self, key: str) -> None:
        if self.redis_available:
            try:
                self.client.delete(key)
            except Exception:
                self.redis_available = False
        self.memory.pop(key, None)

    def get_or_load(self, key: str, loader: Callable[[], object]):
        value = self.get(key)
        if value is not None:
            return value, "hit"
        value = loader()
        self.set(key, value)
        return value, "miss"
