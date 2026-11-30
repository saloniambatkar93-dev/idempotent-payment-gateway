from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_admin
from app.models import Payment
from app.routers.payments import build_summary
from app.schemas import AdminPaymentOut, SummaryOut

router = APIRouter(prefix="/admin", tags=["Admin"], dependencies=[Depends(require_admin)])


@router.get("/transactions", response_model=list[AdminPaymentOut])
def all_transactions(limit: int = Query(100, ge=1, le=500), offset: int = Query(0, ge=0),
                     status: str | None = None, db: Session = Depends(get_db)):
    q = select(Payment)
    if status:
        q = q.where(Payment.status == status.upper())
    return db.scalars(q.order_by(Payment.created_at.desc()).limit(limit).offset(offset)).all()


@router.get("/stats", response_model=SummaryOut)
def stats(db: Session = Depends(get_db)):
    return build_summary(db)
