"""Scenario 1 + basic API behaviour."""
from tests.conftest import db_count, pay


def test_single_payment_is_created_and_processed(client, auth):
    r = pay(client, auth, amount="250.50")
    assert r.status_code == 201
    body = r.json()
    assert body["status"] == "SUCCESS"
    assert body["amount"] in ("250.50", 250.5)
    assert body["attempt_count"] == 1
    assert r.headers["Idempotent-Replayed"] == "false"
    assert db_count("payments") == 1


def test_missing_idempotency_key_is_rejected(client, auth):
    r = client.post("/payments", json={"amount": "10.00"}, headers=auth)
    assert r.status_code == 422



def test_invalid_amounts_are_rejected(client, auth):
    for bad in ("0", "-5", "10.999", "abc"):
        assert pay(client, auth, amount=bad).status_code == 422
    assert db_count("payments") == 0


def test_payment_requires_login(client):
    r = client.post("/payments", json={"amount": "10.00"}, headers={"Idempotency-Key": "abcdefgh1"})
    assert r.status_code == 401


def test_failed_payment(client, auth):
    r = pay(client, auth, description="please fail")
    assert r.status_code == 201
    assert r.json()["status"] == "FAILED"
    assert r.json()["failure_reason"]


def test_users_only_see_their_own_payments(client, auth, auth2):
    pid = pay(client, auth).json()["id"]
    assert client.get(f"/payments/{pid}", headers=auth2).status_code == 404
    assert client.get("/payments", headers=auth2).json() == []
    assert len(client.get("/payments", headers=auth).json()) == 1


def test_summary_counts(client, auth):
    pay(client, auth, amount="10.00")
    pay(client, auth, amount="5.00")
    pay(client, auth, description="fail")
    s = client.get("/payments/summary", headers=auth).json()
    assert s["total_transactions"] == 3 and s["successful"] == 2 and s["failed"] == 1
    assert float(s["total_amount"]) == 15.0


def test_admin_endpoints(client, auth, admin_auth):
    pay(client, auth)
    assert client.get("/admin/transactions", headers=auth).status_code == 403
    rows = client.get("/admin/transactions", headers=admin_auth).json()
    assert len(rows) == 1 and rows[0]["user_email"] == "alice@example.com"


def test_register_duplicate_email_and_bad_login(client):
    body = {"email": "x@example.com", "full_name": "X Y", "password": "password123"}
    assert client.post("/auth/register", json=body).status_code == 201
    assert client.post("/auth/register", json=body).status_code == 409
    assert client.post("/auth/login", data={"username": "x@example.com", "password": "wrong"}).status_code == 401


def test_health(client):
    assert client.get("/health").json()["database"] == "up"
