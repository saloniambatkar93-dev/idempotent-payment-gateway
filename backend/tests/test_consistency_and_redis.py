"""Database consistency + Redis failure / fallback."""
import uuid

import pytest
from sqlalchemy import text

from app import redis_client
from app.database import engine
from tests.conftest import db_count, pay


def test_every_payment_has_one_key_and_a_clean_audit_trail(client, auth):
    for _ in range(3):
        pay(client, auth)
    pid = pay(client, auth, description="fail-once").json()["id"]
    client.post(f"/payments/{pid}/retry", headers=auth)

    with engine.connect() as conn:
        orphans = conn.scalar(text(
            "SELECT count(*) FROM payments p LEFT JOIN idempotency_keys k ON k.payment_id=p.id WHERE k.id IS NULL"))
        events = [r[0] for r in conn.execute(
            text("SELECT event FROM transaction_logs WHERE payment_id=:p ORDER BY id"), {"p": pid})]
    assert orphans == 0
    assert db_count("payments") == db_count("idempotency_keys") == 4
    assert events == ["CREATED", "PROCESSING_STARTED", "PAYMENT_FAILED",
                      "RETRY_STARTED", "PAYMENT_SUCCEEDED"]


def test_amount_is_stored_exactly(client, auth):
    pay(client, auth, amount="0.10")
    pay(client, auth, amount="0.20")
    with engine.connect() as conn:
        assert str(conn.scalar(text("SELECT sum(amount) FROM payments"))) == "0.30"


class BrokenRedis:
    def __getattr__(self, name):
        def boom(*a, **k):
            raise ConnectionError("redis is down")
        return boom


@pytest.fixture
def redis_down(monkeypatch):
    monkeypatch.setattr(redis_client, "get_client", lambda: BrokenRedis())


def test_payment_works_when_redis_is_down(client, auth, redis_down):
    r = pay(client, auth)
    assert r.status_code == 201 and r.json()["status"] == "SUCCESS"


def test_duplicates_still_blocked_when_redis_is_down(client, auth, redis_down):
    key = str(uuid.uuid4())
    codes = [pay(client, auth, key=key).status_code for _ in range(4)]
    assert codes == [201, 200, 200, 200]
    assert pay(client, auth, key=key, amount="5.00").status_code == 409
    assert db_count("payments") == 1


def test_health_reports_redis_down(client, redis_down):
    assert "down" in client.get("/health").json()["redis"]
