"""Scenarios 2 and 4 + database-level guarantees."""
import uuid

import pytest
from sqlalchemy.exc import IntegrityError

from app.database import SessionLocal
from app.models import IdempotencyKey, Payment
from tests.conftest import db_count, pay, register_and_login


def test_five_clicks_same_key_one_payment(client, auth):
    key = str(uuid.uuid4())
    responses = [pay(client, auth, key=key) for _ in range(5)]
    assert [r.status_code for r in responses] == [201, 200, 200, 200, 200]
    assert len({r.json()["id"] for r in responses}) == 1          # same transaction returned
    assert [r.headers["Idempotent-Replayed"] for r in responses] == ["false"] + ["true"] * 4
    assert db_count("payments") == 1
    assert db_count("idempotency_keys") == 1


def test_same_key_different_amount_returns_409(client, auth):
    key = str(uuid.uuid4())
    assert pay(client, auth, key=key, amount="100.00").status_code == 201
    r = pay(client, auth, key=key, amount="999.00")
    assert r.status_code == 409
    assert db_count("payments") == 1


def test_same_key_different_description_returns_409(client, auth):
    key = str(uuid.uuid4())
    pay(client, auth, key=key, description="a")
    assert pay(client, auth, key=key, description="b").status_code == 409


def test_amount_formatting_does_not_change_hash(client, auth):
    key = str(uuid.uuid4())
    pay(client, auth, key=key, amount="100")
    assert pay(client, auth, key=key, amount="100.00").status_code == 200


def test_different_keys_make_different_payments(client, auth):
    pay(client, auth)
    pay(client, auth)
    assert db_count("payments") == 2


def test_key_scope_is_per_user(client, auth, auth2):
    key = str(uuid.uuid4())
    a = pay(client, auth, key=key)
    b = pay(client, auth2, key=key)
    assert a.status_code == b.status_code == 201
    assert a.json()["id"] != b.json()["id"]


def test_database_constraint_blocks_duplicate_key(client, auth):
    """Even if the application code were buggy, PostgreSQL refuses a second row."""
    key = str(uuid.uuid4())
    pid = pay(client, auth, key=key).json()["id"]
    with SessionLocal() as db:
        existing = db.query(IdempotencyKey).one()
        p2 = Payment(user_id=existing.user_id, amount=5, currency="INR", description="x")
        db.add(p2)
        db.flush()
        db.add(IdempotencyKey(user_id=existing.user_id, key=key, request_hash="h", payment_id=p2.id))
        with pytest.raises(IntegrityError):
            db.flush()
        db.rollback()
    assert db_count("payments") == 1 and pid


def test_works_after_redis_cache_is_cleared(client, auth):
    """The database alone is enough to detect duplicates and conflicts."""
    from app import redis_client
    key = str(uuid.uuid4())
    pay(client, auth, key=key)
    try:
        redis_client.get_client().flushdb()
    except Exception:
        pass
    assert pay(client, auth, key=key).status_code == 200
    assert pay(client, auth, key=key, amount="1.00").status_code == 409
    assert db_count("payments") == 1
