"""Scenario 3: simultaneous identical requests."""
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor

from fastapi.testclient import TestClient

from app.main import app
from tests.conftest import db_count, pay
from app.database import engine
from sqlalchemy import text


def _fire(n, fn):
    """Run fn(i) in n threads, released at the same instant by a barrier."""
    barrier = threading.Barrier(n)

    def worker(i):
        with TestClient(app) as c:  # each thread has its own client
            barrier.wait()
            return fn(c, i)

    with ThreadPoolExecutor(max_workers=n) as pool:
        return list(pool.map(worker, range(n)))


def test_ten_simultaneous_identical_requests_process_once(client, auth):
    key = str(uuid.uuid4())
    results = _fire(10, lambda c, i: pay(c, auth, key=key))

    codes = sorted(r.status_code for r in results)
    assert codes == [200] * 9 + [201], codes                     # exactly one creator
    assert len({r.json()["id"] for r in results}) == 1           # everyone got the same payment
    assert db_count("payments") == 1
    assert db_count("idempotency_keys") == 1
    with engine.connect() as conn:                               # processed exactly once
        started = conn.scalar(text("SELECT count(*) FROM transaction_logs WHERE event='PROCESSING_STARTED'"))
        attempts = conn.scalar(text("SELECT attempt_count FROM payments"))
    assert started == 1 and attempts == 1


def test_simultaneous_different_payload_same_key_creates_one_payment(client, auth):
    key = str(uuid.uuid4())
    results = _fire(6, lambda c, i: pay(c, auth, key=key, amount=str(10 + i % 2)))
    assert db_count("payments") == 1
    assert all(r.status_code in (200, 201, 409) for r in results)
    assert sum(r.status_code == 201 for r in results) == 1


def test_simultaneous_retries_charge_only_once(client, auth):
    pid = pay(client, auth, description="fail-once please").json()["id"]
    assert client.get(f"/payments/{pid}", headers=auth).json()["status"] == "FAILED"

    results = _fire(6, lambda c, i: c.post(f"/payments/{pid}/retry", headers=auth))
    codes = sorted(r.status_code for r in results)
    assert codes == [200] + [409] * 5, codes
    final = client.get(f"/payments/{pid}", headers=auth).json()
    assert final["status"] == "SUCCESS" and final["attempt_count"] == 2
    assert db_count("payments") == 1
