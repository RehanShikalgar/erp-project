import csv
import io
from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Invoice, InvoiceItem, User, Vendor

CSV_COLUMNS = ["invoice_number", "vendor", "date", "description", "quantity", "unit_price", "invoice_total"]


def export_invoices(db: Session, user: User) -> list[dict]:
    rows = db.execute(
        select(Invoice, Vendor.name)
        .join(Vendor, Invoice.vendor_id == Vendor.id)
        .where(Invoice.user_id == user.id)
        .order_by(Invoice.invoice_date, Invoice.id)
    ).all()
    items = defaultdict(list)
    for item in db.scalars(
        select(InvoiceItem)
        .join(Invoice, InvoiceItem.invoice_id == Invoice.id)
        .where(Invoice.user_id == user.id)
        .order_by(InvoiceItem.id)
    ):
        items[item.invoice_id].append(
            {"description": item.description, "quantity": str(item.quantity), "unit_price": str(item.unit_price)}
        )
    return [
        {
            "invoice_number": inv.invoice_number,
            "vendor": vendor_name,
            "date": inv.invoice_date.isoformat(),
            "total": str(inv.total),
            "items": items[inv.id],
        }
        for inv, vendor_name in rows
    ]


def _safe(text: str) -> str:
    return "'" + text if text[:1] in ("=", "+", "-", "@") else text


def to_csv(invoices: list[dict]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(CSV_COLUMNS)
    for inv in invoices:
        for item in inv["items"]:
            writer.writerow([
                _safe(inv["invoice_number"]),
                _safe(inv["vendor"]),
                inv["date"],
                _safe(item["description"]),
                item["quantity"],
                item["unit_price"],
                inv["total"],
            ])
    return buffer.getvalue()