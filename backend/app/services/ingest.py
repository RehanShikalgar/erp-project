from sqlalchemy.orm import Session

from app.models import User
from app.schemas.invoices import FileReport
from app.services.anomaly import detect
from app.services.builder import build_invoices
from app.services.invoices import save_invoice
from app.services.mapper import map_columns
from app.services.readers import ReadError, read_table


def ingest_file(db: Session, user: User, filename: str, content: bytes) -> FileReport:
    try:
        df = read_table(filename, content)
    except ReadError as exc:
        return FileReport(filename=filename, status="rejected", errors=[str(exc)])

    mapping = map_columns(list(df.columns))
    if mapping.missing:
        return FileReport(
            filename=filename,
            status="rejected",
            errors=["Missing columns: " + ", ".join(mapping.missing)],
        )

    review = [f"{m.column} -> {m.field} ({m.score})" for m in mapping.matches.values() if m.need_review]
    if review:
        return FileReport(filename=filename, status="needs_review", review=review)

    built = build_invoices(df, mapping)
    for invoice in built.invoices:
        saved = save_invoice(db, user, invoice)
        detect(db, saved)

    if not built.errors:
        status = "saved"
    elif built.invoices:
        status = "partly_saved"
    else:
        status = "rejected"
    return FileReport(filename=filename, status=status, saved=len(built.invoices), errors=built.errors)