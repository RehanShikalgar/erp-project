from datetime import datetime

from pydantic import BaseModel, ConfigDict


class AlertOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    invoice_id: int
    rule: str
    severity: str
    message: str
    is_reviewed: bool
    reviewed_at: datetime | None
    created_at: datetime