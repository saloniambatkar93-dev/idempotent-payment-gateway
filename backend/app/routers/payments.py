import uuid

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.models import Payment, PaymentStatus, User
from app.schemas import PaymentCreate, PaymentDetailOut, PaymentOut, SummaryOut
from app.services import payment_service as svc

router = APIRouter(prefix="/payments", tags=["Payments"])


def _own_payment(db: Session, user: User, payment_id: uuid.UUID) -> Payment:
    payment = db.get(Payment, payment_id)
    if not payment or payment.user_id != user.id:  # 404 (not 403) so IDs can't be probed
        raise HTTPException(404, "Payment not found")
    return payment


@router.post("", response_model=PaymentOut, status_code=201,
             responses={200: {"description": "Replay of an earlier identical request"},
                        409: {"description": "Key reused with a different payload"}})
def create_payment(
    body: PaymentCreate,
    response: Response,
    idempotency_key: str = Header(..., alias="Idempotency-Key", min_length=8, max_length=128,
                                  description="Client-generated unique key (e.g. a UUID)"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    try:
        payment, replayed = svc.create_payment(db, user, idempotency_key, body)
    except svc.IdempotencyConflict as exc:
        raise HTTPException(409, str(exc))
    response.headers["Idempotent-Replayed"] = "true" if replayed else "false"
    if replayed:
        response.status_code = 200  # not newly created
    return payment


@router.get("", response_model=list[PaymentOut])
def list_payments(limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0),
                  status: str | None = Query(None), db: Session = Depends(get_db),
                  user: User = Depends(get_current_user)):
    q = select(Payment).where(Payment.user_id == user.id)
    if status:
        q = q.where(Payment.status == status.upper())
    return db.scalars(q.order_by(Payment.created_at.desc()).limit(limit).offset(offset)).all()


@router.get("/summary", response_model=SummaryOut)
def summary(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return build_summary(db, Payment.user_id == user.id)


@router.get("/{payment_id}", response_model=PaymentDetailOut)
def get_payment(payment_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return _own_payment(db, user, payment_id)


@router.post("/{payment_id}/retry", response_model=PaymentOut,
             responses={409: {"description": "Payment is not in FAILED state"}})
def retry(payment_id: uuid.UUID, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    payment = _own_payment(db, user, payment_id)
    try:
        return svc.retry_payment(db, payment)
    except svc.InvalidPaymentState as exc:
        raise HTTPException(409, str(exc))


def build_summary(db: Session, *conditions) -> SummaryOut:
    def count(*extra):
        return db.scalar(select(func.count()).select_from(Payment).where(*conditions, *extra)) or 0
    total_amount = db.scalar(select(func.coalesce(func.sum(Payment.amount), 0)).where(
        *conditions, Payment.status == PaymentStatus.SUCCESS))
    return SummaryOut(
        total_transactions=count(),
        successful=count(Payment.status == PaymentStatus.SUCCESS),
        failed=count(Payment.status == PaymentStatus.FAILED),
        in_progress=count(Payment.status.in_([PaymentStatus.PENDING, PaymentStatus.PROCESSING])),
        total_amount=total_amount,
    )
