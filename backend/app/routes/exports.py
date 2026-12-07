from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse, Response
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import User
from app.services.exports import export_invoices, to_csv

router = APIRouter(prefix="/export", tags=["export"])


@router.get("/invoices.json")
def export_json(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return JSONResponse(
        export_invoices(db, user),
        headers={"Content-Disposition": 'attachment; filename="invoices.json"'},
    )


@router.get("/invoices.csv")
def export_csv(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return Response(
        content=to_csv(export_invoices(db, user)),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="invoices.csv"'},
    )