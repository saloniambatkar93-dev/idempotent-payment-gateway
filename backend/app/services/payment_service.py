"""Core idempotency + payment processing logic.

HOW IDEMPOTENCY WORKS (read this before the presentation!)
----------------------------------------------------------
1. The client sends an `Idempotency-Key` header with every payment request.
2. We hash the payload (amount, currency, description) with SHA-256.
3. Fast path: look the key up in Redis. If found -> same hash? replay : 409.
4. Source of truth: in ONE database transaction we INSERT the payment and the
   idempotency_keys row. UNIQUE(user_id, key) means that if two identical requests
   arrive at the same time, PostgreSQL lets exactly one INSERT win. The other gets an
   IntegrityError, rolls back (so it created no payment) and replays the winner's payment.
5. Only the winner processes the payment. Processing "claims" the payment with an atomic
   `UPDATE ... WHERE status = <expected>`; if the UPDATE touches 0 rows someone else
   already owns it, so nothing is processed twice.
"""
import hashlib
import json
import random
import time
import uuid

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import redis_client
from app.config import settings
from app.models import IdempotencyKey, Payment, PaymentStatus, TransactionLog, User, utcnow
from app.schemas import PaymentCreate


class IdempotencyConflict(Exception):
    """Same Idempotency-Key reused with a different payload (HTTP 409)."""


class InvalidPaymentState(Exception):
    """Operation not allowed in the payment's current state (HTTP 409)."""


def compute_request_hash(p: PaymentCreate) -> str:
    canonical = json.dumps(
        {"amount": str(p.amount), "currency": p.currency, "description": p.description},
        sort_keys=True, separators=(",", ":"),
    )
    return hashlib.sha256(canonical.encode()).hexdigest()


def _log(db: Session, payment_id, event, from_status, to_status, message=""):
    db.add(TransactionLog(payment_id=payment_id, event=event, from_status=from_status,
                          to_status=to_status, message=message))


def create_payment(db: Session, user: User, key: str, payload: PaymentCreate) -> tuple[Payment, bool]:
    """Returns (payment, replayed). replayed=True means no new payment was created."""
    request_hash = compute_request_hash(payload)

    # --- Step 1: Redis fast path (optional) ---
    cached = redis_client.cache_get(user.id, key)
    if cached:
        if cached["hash"] != request_hash:
            raise IdempotencyConflict("Idempotency-Key was already used with a different request payload")
        payment = db.get(Payment, uuid.UUID(cached["payment_id"]))
        if payment:
            return payment, True

    # --- Step 2: Database transaction (source of truth) ---
    try:
        payment = Payment(user_id=user.id, amount=payload.amount, currency=payload.currency,
                          description=payload.description, status=PaymentStatus.PENDING)
        db.add(payment)
        db.flush()  # get payment.id
        db.add(IdempotencyKey(user_id=user.id, key=key, request_hash=request_hash, payment_id=payment.id))
        _log(db, payment.id, "CREATED", None, PaymentStatus.PENDING, "Payment created")
        db.commit()  # <-- UNIQUE(user_id, key) is enforced here
    except IntegrityError:
        db.rollback()  # our payment row disappears too: nothing was charged
        return _replay_from_db(db, user, key, request_hash), True

    redis_client.cache_set(user.id, key, request_hash, payment.id)
    process_payment(db, payment.id)
    db.refresh(payment)
    return payment, False


def _replay_from_db(db: Session, user: User, key: str, request_hash: str) -> Payment:
    record = db.scalar(select(IdempotencyKey).where(
        IdempotencyKey.user_id == user.id, IdempotencyKey.key == key))
    if record is None:
        raise RuntimeError("Integrity error without an idempotency record")
    if record.request_hash != request_hash:
        raise IdempotencyConflict("Idempotency-Key was already used with a different request payload")
    redis_client.cache_set(user.id, key, request_hash, record.payment_id)  # warm the cache
    return db.get(Payment, record.payment_id)


def _simulate_gateway(description: str, attempt: int) -> tuple[bool, str]:
    """Fake bank. 'fail' in description => always fails, 'fail-once' => fails 1st attempt only."""
    desc = description.lower()
    if "fail-once" in desc:
        return (attempt > 1, "Simulated temporary bank error")
    if "fail" in desc:
        return (False, "Simulated bank decline")
    if random.random() < settings.SIMULATED_FAILURE_RATE:
        return (False, "Random simulated network failure")
    return (True, "")


def process_payment(db: Session, payment_id, retry: bool = False) -> bool:
    """Claim the payment atomically, simulate the bank call, store the result.
    Returns False if another worker already claimed it (nothing is processed)."""
    expected = PaymentStatus.FAILED if retry else PaymentStatus.PENDING

    claimed = db.execute(
        update(Payment)
        .where(Payment.id == payment_id, Payment.status == expected)
        .values(status=PaymentStatus.PROCESSING, attempt_count=Payment.attempt_count + 1,
                failure_reason=None, updated_at=utcnow())
        .returning(Payment.attempt_count, Payment.description)
    ).first()
    if claimed is None:
        db.rollback()
        return False
    attempt, description = claimed
    _log(db, payment_id, "RETRY_STARTED" if retry else "PROCESSING_STARTED",
         expected, PaymentStatus.PROCESSING, f"Attempt {attempt}")
    db.commit()

    time.sleep(settings.PROCESSING_DELAY_SECONDS)  # pretend to talk to a bank

    ok, reason = _simulate_gateway(description, attempt)
    final = PaymentStatus.SUCCESS if ok else PaymentStatus.FAILED
    db.execute(update(Payment).where(Payment.id == payment_id)
               .values(status=final, failure_reason=None if ok else reason, updated_at=utcnow()))
    _log(db, payment_id, "PAYMENT_SUCCEEDED" if ok else "PAYMENT_FAILED",
         PaymentStatus.PROCESSING, final, reason or "Bank approved")
    db.commit()
    return True


def retry_payment(db: Session, payment: Payment) -> Payment:
    """Retry re-uses the SAME payment row. It never creates a new payment or a new charge."""
    if payment.status != PaymentStatus.FAILED:
        raise InvalidPaymentState(f"Payment is {payment.status}; only FAILED payments can be retried")
    if not process_payment(db, payment.id, retry=True):
        raise InvalidPaymentState("Payment is already being retried by another request")
    db.refresh(payment)
    return payment
