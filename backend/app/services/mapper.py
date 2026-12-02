import re
from dataclasses import dataclass
from difflib import SequenceMatcher

SYNONYMS = {
    "invoice_number": ["invoicenumber", "invoiceno", "invno", "invoice", "billno", "billnumber", "invoiceid", "documentno", "invnum"],
    "vendor": ["vendor", "vendorname", "supplier", "suppliername", "seller", "party", "partyname", "billedby", "company"],
    "date": ["date", "invoicedate", "billdate", "invdate", "issuedate", "documentdate"],
    "description": ["description", "item", "itemname", "itemdescription", "product", "productname", "particulars", "details"],
    "quantity": ["quantity", "qty", "units", "nofunits"],
    "unit_price": ["unitprice", "price", "rate", "priceperunit", "unitcost", "unitrate"],
    "total": ["invoicetotal", "totalamount", "grandtotal", "invoiceamount", "billamount"],
}

REQUIRED = ["invoice_number", "vendor", "date", "description", "quantity", "unit_price"]
MIN_SCORE = 0.6
AUTO_SCORE = 0.85

@dataclass
class Match:
    field: str
    column: str
    score: float

    @property
    def need_review(self) -> bool:
        return self.score < AUTO_SCORE

@dataclass
class MappingResult:
    matches: dict[str, Match]
    missing: list[str]
    unused: list[str]

def norm(name: str) ->str:
    return re.sub(r"[^a-z0-9]","",name.lower())

def score(column: str, field: str) ->float:
    n=norm(column)
    return max(SequenceMatcher(None, n, s).ratio() for s in SYNONYMS[field])

def map_columns(columns: list[str]) -> MappingResult:
    pairs = sorted(((score(c, f), f, c) for c in columns for f in SYNONYMS), reverse = True)

    matches: dict[ste, Match] = {}
    used: set[str] = set()

    for s, f, c in pairs:
        if s < MIN_SCORE:
            break

        if f in matches or c in used:
            continue

        matches[f] = Match(f, c, round(s, 2))
        used.add(c)

        missing = [f for f in REQUIRED if f not in matches]
        unused = [c for c in columns if c not in matches]

        return MappingResult(matches, missing, unused)