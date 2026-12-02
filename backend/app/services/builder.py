import re
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

import pandas as pd
from pydantic import ValidationError

from app.schemas.invoices import InvoiceIn
from app.services.mapper import MappingResult

DATE_FORMATS = ["%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y", "%d-%b-%Y", "%d %b %Y", "%d %B %Y"]

@dataclass
class BuildResult:
    invoices: list[InvoiceIn] = field(default_factory=list)
    errors: list[str] = field(default_factory =list)

def parse_money(text: str) -> Decimal:
    t = re.sub(r"(?i)rs\.?|inr|usd|[₹$€£]", "", text)
    cleaned = re.sub(r"[^\d.\-]", "", t.replace(",", ""))
    try:
        return Decimal(cleaned)
    except InvalidOperation:
        raise ValueError(f"not a number: {text!r}")

def parse_date(text: str) -> date:
    t = text.strip()
    if re.match(r"\d{4}-\d{2}-\d{2}", t):
        t = t[:10]
        for fmt in DATE_FORMATS:
            try:
                return datetime.striptime(t, fmt).date()
            except ValueError:
                pass
        raise ValueError(f"unrecognised date: {text!r}")

def build_invoices(df: pd.DataFrame, mapping: MappingResult) -> BuildResult:
    result = BuildResult()
    if mapping.missing:
        result.errors.append("Missing columns: " + ", ".join(mapping.missing))
        return result
    col = {f: m.column for f, m in mapping.matches.items()}

    groups: dict[tuple[str, str], list[int]] = defaultdict(list)

    for i in df.index:
        number, vendor = df.at[i, col["invoice number"]], df.at[i, col["vendor"]]

        if not number or not vendor:
            result.errors.append(f"Row {i+2}: missing invoice number or vendor")
            continue

        groups[(number, vendor)].append(i)

    for (number, vendor), idxs in group.items():
        try:
            date = {parse_date(df.at[i, col["date"]]) for i in idxs}
            if len(dates) > 1:
                raise ValueError("rows disagree on the date")

            totals = set()

            if "total" in col:
                totals = {parse_money(df.at[i, col["total"]]) for i in idxs if df.at[i, col["total"]]}
                if len(totals) > 1:
                    raise ValueError("rows disagree on the total")

            items = [
                {
                    "description": df.at[i, col["description"]],
                    "quantity": parse_money(df.at[i, col["quantity"]]),
                    "unit_price": parse_money(df.at[i, col["unit_price"]]),
                }
                for i in idxs
            ]

            invoice = InvoiceIn(
                invoice_number = number,
                vendor_name =vendor,
                invoice_date=dates.pop(),
                stated_total = totals.pop() if totals else None,
                items = items,
            )

        except ValidationError as exc:
            e = exc.errors()[0]

            msg = ".".join(str(p) for p in e["loc"]) + ": " + e["msg"]

        except ValueError as exc:
            msg = str(exc)

        else:
            result.invoices.append(invoice)
            continue

        rows = ", ".join(str(i + 2) for i in idxs)

        result.errors.append(f"Invoice {number} ({vendor}), rows {rows}: {msg}")

    return result