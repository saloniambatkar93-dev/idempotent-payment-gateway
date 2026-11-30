"""Scenario 5: retry follows the original transaction's state."""
import uuid

from tests.conftest import db_count, pay


def test_retry_after_temporary_failure_succeeds_without_new_payment(client, auth):
    first = pay(client, auth, description="fail-once order").json()
    assert first["status"] == "FAILED"

    r = client.post(f"/payments/{first['id']}/retry", headers=auth)
    assert r.status_code == 200
    body = r.json()
    assert body["id"] == first["id"] and body["status"] == "SUCCESS" and body["attempt_count"] == 2
    assert db_count("payments") == 1


def test_retry_of_successful_payment_is_refused(client, auth):
    pid = pay(client, auth).json()["id"]
    r = client.post(f"/payments/{pid}/retry", headers=auth)
    assert r.status_code == 409
    assert client.get(f"/payments/{pid}", headers=auth).json()["attempt_count"] == 1


def test_retry_of_permanent_failure_stays_failed(client, auth):
    pid = pay(client, auth, description="fail").json()["id"]
    r = client.post(f"/payments/{pid}/retry", headers=auth)
    assert r.status_code == 200 and r.json()["status"] == "FAILED" and r.json()["attempt_count"] == 2


def test_replaying_key_after_failure_does_not_charge_again(client, auth):
    key = str(uuid.uuid4())
    pay(client, auth, key=key, description="fail-once")
    again = pay(client, auth, key=key, description="fail-once")
    assert again.status_code == 200 and again.json()["status"] == "FAILED"
    assert again.json()["attempt_count"] == 1      # no hidden second attempt
    assert db_count("payments") == 1


def test_retry_someone_elses_payment_is_404(client, auth, auth2):
    pid = pay(client, auth, description="fail").json()["id"]
    assert client.post(f"/payments/{pid}/retry", headers=auth2).status_code == 404
