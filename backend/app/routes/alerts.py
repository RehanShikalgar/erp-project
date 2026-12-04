from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import AnomalyAlert, Invoice, User
from app.schemas.alerts import AlertOut

router = APIRouter(prefix="/alerts", tags=["alerts"])

@router.get("", response_model = list[AlertOut])
def list_alerts(
    reviewed: bool | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    query = (
        select(AnomalyAlert)
        .join(Invoice, AnomalyAlert.invoice_id == Invoice.id)
        .where(Invoice.user_id == user.id)
    )
    if reviewed is not None:
        query = query.where(AnomalyAlert.is_reviewed == reviewed)
    return db.scalars(query.order_by(AnomalyAlert.created_at.desc(), AnomalyAlert.id.desc())).all()


@router.patch("/{alert_id}/review", response_model=AlertOut)
def mark_reviewed(
    alert_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    alert = db.scalar(
        select(AnomalyAlert)
        .join(Invoice, AnomalyAlert.invoice_id == Invoice.id)
        .where(AnomalyAlert.id == alert_id, Invoice.user_id == user.id)
    )
    if alert is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alert not found")
    alert.is_reviewed = True
    alert.reviewed_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(alert)
    return alert