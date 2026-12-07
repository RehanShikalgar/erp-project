from decimal import Decimal

import pytest

from app.services.builder import build_invoices, parse_date, parse_money
from app.services.mapper import map_columns
from app.services.readers import ReadError, read_table


def test_mapper_maps_common_headings():
    result = map_columns(["Inv No", "Supplier Name", "Bill Date", "Item Description", "Qty", "Rate", "Notes"])
    assert result.missing == []
    assert result.matches["invoice_number"].column == "Inv No"
    assert result.matches["unit_price"].column == "Rate"
    assert result.unused == ["Notes"]


def test_mapper_reports_missing_columns():
    result = map_columns(["Bill Number", "Party", "Dt", "Particulars", "Nos", "Amt"])
    assert "quantity" in result.missing
    assert "unit_price" in result.missing


def test_mapper_flags_low_confidence_match():
    result = map_columns(["Bill Number", "Party", "Dt", "Particulars", "Nos", "Amt"])
    assert result.matches["date"].need_review


@pytest.mark.parametrize("text,expected", [
    ("500", Decimal("500")),
    ("1,200.50", Decimal("1200.50")),
    ("Rs. 500", Decimal("500")),
    ("₹1,200.50", Decimal("1200.50")),
])
def test_parse_money(text, expected):
    assert parse_money(text) == expected


def test_parse_money_rejects_text():
    with pytest.raises(ValueError):
        parse_money("abc")


def test_parse_date_formats():
    assert parse_date("2026-11-01").isoformat() == "2026-11-01"
    assert parse_date("01/11/2026").isoformat() == "2026-11-01"
    assert parse_date("2026-11-03 00:00:00").isoformat() == "2026-11-03"


def test_parse_date_rejects_text():
    with pytest.raises(ValueError):
        parse_date("bad date")


def test_reader_rejects_unsupported_and_empty_files():
    with pytest.raises(ReadError):
        read_table("scan.pdf", b"x")
    with pytest.raises(ReadError):
        read_table("empty.csv", b"a,b\n")


def test_builder_groups_rows_and_collects_errors():
    csv = (
        b"Inv No,Supplier,Bill Date,Item,Qty,Rate\n"
        b"INV-1,Acme,01/11/2026,Paper,10,50\n"
        b"INV-1,Acme,01/11/2026,Pens,5,20\n"
        b"INV-2,Beta,bad date,Ink,2,300\n"
        b"INV-3,Beta,02/11/2026,Ink,0,300\n"
    )
    df = read_table("a.csv", csv)
    result = build_invoices(df, map_columns(list(df.columns)))
    assert len(result.invoices) == 1
    assert len(result.invoices[0].items) == 2
    assert len(result.errors) == 2