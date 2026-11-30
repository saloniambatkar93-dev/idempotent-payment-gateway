"""Test setup. Tests need PostgreSQL (real concurrency!). Redis is optional: if it is
down the app falls back to the database, which is itself a feature we test."""
import os
import uuid

# --- configure BEFORE importing the app ---
_base = os.environ["DATABASE_URL"]
_test_url = os.environ.get("TEST_DATABASE_URL") or (_base.rsplit("/", 1)[0] + "/" + _base.rsplit("/", 1)[1].split("?")[0] + "_test")
os.environ["DATABASE_URL"] = _test_url
os.environ["PROCESSING_DELAY_SECONDS"] = "0.3"   # long enough for requests to overlap
os.environ["SIMULATED_FAILURE_RATE"] = "0"
os.environ.setdefault("JWT_SECRET", "test-secret-not-for-production")
os.environ["ADMIN_EMAIL"] = ""

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine, text  # noqa: E402
from sqlalchemy.engine import make_url  # noqa: E402

from app import redis_client  # noqa: E402
from app.database import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import User  # noqa: E402
from app.security import hash_password  # noqa: E402


def _ensure_test_database():
    url = make_url(_test_url)
    admin = create_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as conn:
        exists = conn.scalar(text("SELECT 1 FROM pg_database WHERE datname = :n"), {"n": url.database})
        if not exists:
            conn.execute(text(f'CREATE DATABASE "{url.database}"'))
    admin.dispose()


@pytest.fixture(scope="session", autouse=True)
def _schema():
    _ensure_test_database()
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield


@pytest.fixture(autouse=True)
def _clean():
    with engine.begin() as conn:
        conn.execute(text("TRUNCATE transaction_logs, idempotency_keys, payments, users RESTART IDENTITY CASCADE"))
    try:
        r = redis_client.get_client()
        for k in r.scan_iter("idem:*"):
            r.delete(k)
    except Exception:
        pass
    yield


@pytest.fixture
def client():
    return TestClient(app)


def register_and_login(client: TestClient, email: str, admin: bool = False) -> dict:
    client.post("/auth/register", json={"email": email, "full_name": "Test User", "password": "password123"})
    if admin:
        with SessionLocal() as db:
            u = db.query(User).filter_by(email=email).one()
            u.is_admin = True
            db.commit()
    r = client.post("/auth/login", data={"username": email, "password": "password123"})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture
def auth(client):
    return register_and_login(client, "alice@example.com")


@pytest.fixture
def auth2(client):
    return register_and_login(client, "bob@example.com")


@pytest.fixture
def admin_auth(client):
    return register_and_login(client, "admin@example.com", admin=True)


def pay(client, headers, key=None, amount="100.00", description="Test order", **kw):
    """Helper: POST /payments with an Idempotency-Key."""
    key = key or str(uuid.uuid4())
    return client.post("/payments", json={"amount": amount, "currency": "INR", "description": description},
                       headers={**headers, "Idempotency-Key": key}, **kw)


def db_count(table: str) -> int:
    with engine.connect() as conn:
        return conn.scalar(text(f"SELECT count(*) FROM {table}"))
