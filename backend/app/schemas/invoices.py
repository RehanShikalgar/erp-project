from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class ItemIn(BaseModel):
    description: str = Field(min_length=1, max_length=255)
    quantity: Decimal = Field(gt=0)
    unit_price: Decimal = Field(ge=0)


class InvoiceIn(BaseModel):
    invoice_number: str = Field(min_length=1, max_length=50)
    vendor_name: str = Field(min_length=1, max_length=200)
    invoice_date: date
    stated_total: Decimal | None = None
    items: list[ItemIn] = Field(min_length=1)


class ItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    description: str
    quantity: Decimal
    unit_price: Decimal


class InvoiceOut(BaseModel):
    id: int
    invoice_number: str
    vendor_name: str
    invoice_date: date
    total: Decimal


class InvoiceDetail(InvoiceOut):
    items: list[ItemOut]


class FileReport(BaseModel):
    filename: str
    status: str
    saved: int = 0
    errors: list[str] = []
    review: list[str] = []


class UploadReport(BaseModel):
    files: list[FileReport]