"""Redis is ONLY a fast cache for idempotency lookups. PostgreSQL is the source of truth,
so every function here swallows Redis errors and the system keeps working without Redis."""
import json
import logging

import redis

from app.config import settings

log = logging.getLogger("redis_cache")
_client: redis.Redis | None = None


def get_client() -> redis.Redis:
    global _client
    if _client is None:
        _client = redis.Redis.from_url(
            settings.REDIS_URL, decode_responses=True,
            socket_connect_timeout=0.5, socket_timeout=0.5,
        )
    return _client


def _k(user_id, key: str) -> str:
    return f"idem:{user_id}:{key}"


def cache_get(user_id, key: str) -> dict | None:
    try:
        raw = get_client().get(_k(user_id, key))
        return json.loads(raw) if raw else None
    except Exception as exc:  # noqa: BLE001 - any Redis problem => fallback to DB
        log.warning("Redis unavailable on GET, falling back to DB: %s", exc)
        return None


def cache_set(user_id, key: str, request_hash: str, payment_id) -> None:
    try:
        get_client().set(
            _k(user_id, key),
            json.dumps({"hash": request_hash, "payment_id": str(payment_id)}),
            ex=settings.IDEMPOTENCY_CACHE_TTL_SECONDS,
        )
    except Exception as exc:  # noqa: BLE001
        log.warning("Redis unavailable on SET, continuing without cache: %s", exc)


def redis_ok() -> bool:
    try:
        return bool(get_client().ping())
    except Exception:  # noqa: BLE001
        return False
