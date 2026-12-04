from fastapi import APIRouter, Depends, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import Invoice, InvoiceItem, User, Vendor
from app.schemas.invoices import FileReport, InvoiceDetail, InvoiceOut, ItemOut, UploadReport
from app.services.ingest import ingest_file

router = APIRouter(prefix="/invoices", tags=["invoices"])

MAX_FILES = 20
MAX_BYTES = 5 * 1024 * 1024

@router.post("/upload", response_model = UploadReport)
def upload(
    files: list[UploadFile],
    db: Session= Depends(get_db),
    user: User= Depends(get_current_user)
):
    if not files or len(files) > MAX_FILES:
        raise HTTPException(status_code= status.HTTP_400_BAD_REQUEST, detail=f"Send between 1 and {MAX_FILES} files")

    reports = []

    for f in files:
        name = f.filename or "unnamed"
        content = f.file.read(MAX_BYTES + 1)
        if len(content) > MAX_BYTES:
            reports.append(FileReport(filename=name, status="rejected", errors=["File is larger than 5 MB"]))
            continue
        reports.append(ingest_file(db, user, name, content))
    return UploadReport(files = reports)


@router.get("", response_model=list[InvoiceOut])
def list_invoices(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = db.execute(
        select(Invoice, Vendor.name)
        .join(Vendor, Invoice.vendor_id == Vendor.id)
        .where(Invoice.user_id == user.id)
        .order_by(Invoice.invoice_date.desc(), Invoice.id.desc())
    ).all()
    return [
        InvoiceOut(id=i.id, invoice_number=i.invoice_number, vendor_name=name, invoice_date=i.invoice_date, total=i.total)
        for i, name in rows
    ]

@router.get("/{invoice_id}", response_model=InvoiceDetail)
def get_invoice(invoice_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    row = db.execute(
        select(Invoice, Vendor.name)
        .join(Vendor, Invoice.vendor_id == Vendor.id)
        .where(Invoice.id == invoice_id, Invoice.user_id == user.id)
    ).first()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invoice not found")
    inv, name = row
    items = db.scalars(select(InvoiceItem).where(InvoiceItem.invoice_id == inv.id).order_by(InvoiceItem.id)).all()
    return InvoiceDetail(
        id=inv.id,
        invoice_number=inv.invoice_number,
        vendor_name=name,
        invoice_date=inv.invoice_date,
        total=inv.total,
        items=[ItemOut.model_validate(x) for x in items],
    )
