from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AnomalyAlert, Invoice, InvoiceItem

TOLERANCE = Decimal("0.01")

def _alert(invoice: Invoice, rule: str, severity: str, message: str) -> AnomalyAlert:
    return AnomalyAlert(invoice_id=invoice.id, rule=rule, severity=severity, message=message[:255])

def check_duplicate_number(db: Session, invoice: Invoice) -> AnomalyAlert | None:
    other = db.scalar(
        select(Invoice.id)
        .where(
            Invoice.user_id == invoice.user_id,
            Invoice.vendor_id == invoice.vendor_id,
            Invoice.invoice_number == invoice.invoice_number,
            Invoice.id != invoice.id,
        )
        .limit(1)
    )
    if other is None:
        return None
    return _alert(
        invoice,
        "duplicate_number",
        "high",
        f"Invoice number {invoice.invoice_number} was already recorded for this vendor (invoice id {other}).",
    )

def check_total_mismatch(db: Session, invoice: Invoice) -> AnomalyAlert | None:
    items = db.scalars(select(InvoiceItem).where(InvoiceItem.invoice_id == invoice.id)).all()
    if not items:
        return None
    lines = sum((i.quantity * i.unit_price for i in items), Decimal("0"))
    diff = abs(invoice.total - lines)
    if diff <= TOLERANCE:
        return None
    return _alert(
        invoice,
        "total_mismatch",
        "high",
        f"Total {invoice.total} does not match the line items, which add up to {lines:.2f} (difference {diff:.2f}).",
    )


CHECKS = [check_duplicate_number, check_total_mismatch]


def detect(db: Session, invoice: Invoice) -> list[AnomalyAlert]:
    alerts = []
    for check in CHECKS:
        alert = check(db, invoice)
        if alert is not None:
            alerts.append(alert)
    db.add_all(alerts)
    db.commit()
    return alerts