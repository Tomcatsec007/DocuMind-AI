from pathlib import Path
import pandas as pd
import pytest
from backend.extractors.csv_extractor import extract_csv
from backend.extractors.excel_extractor import extract_excel
from backend.extractors.pdf_extractor import extract_pdf
from backend.validators.financial_validator import validate_invoice

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT / "test_samples"


def test_csv_extracts_invoice_fields():
    data = extract_csv(str(SAMPLES / "invoice_1001.csv"))
    assert data["invoice_number"] == "INV-1001"
    assert data["subtotal"] == 1000
    assert data["total"] == 1150


def test_csv_missing_fields_are_null_not_exceptions():
    data = extract_csv(str(SAMPLES / "invoice_missing_subtotal.csv"))
    assert data["subtotal"] is None
    assert data["line_items"] is not None


def test_excel_extracts_first_invoice_sheet():
    data = extract_excel(str(SAMPLES / "invoice_2001.xlsx"))
    assert data["invoice_number"]
    assert data["subtotal"] is not None
    assert data["_source_metadata"]["worksheets"]


def test_pdf_extracts_all_pages():
    data = extract_pdf(str(SAMPLES / "invoice_3001.pdf"))
    assert data["total_pages"] >= 1
    assert len(data["pages"]) == data["total_pages"]
    assert data["full_text"].strip()


def test_validator_detects_total_mismatch():
    data = {"invoice_number": "I-1", "invoice_date": "2026-01-01", "supplier": "S", "customer": "C", "subtotal": 100, "tax": 10, "total": 999, "currency": "USD", "line_items": [{"description": "x", "quantity": 1, "unit_price": 100}]}
    result = validate_invoice(data)
    assert result["validation_status"] == "failed"
    assert any("Total mismatch" in error for error in result["errors"])


def test_corrupt_excel_returns_clear_error(tmp_path):
    corrupt = tmp_path / "broken.xlsx"
    corrupt.write_text("not an excel file")
    with pytest.raises(ValueError, match="Unable to read Excel"):
        extract_excel(str(corrupt))


def test_csv_combines_multiple_line_items_for_one_invoice(tmp_path):
    csv_file = tmp_path / "multi_line.csv"
    csv_file.write_text(
        "invoice_number,supplier,customer,invoice_date,subtotal,tax,total,currency,description,quantity,unit_price\n"
        "INV-M1,Sample Ltd,Buyer,2026-01-01,300,30,330,BDT,Pen,2,50\n"
        "INV-M1,Sample Ltd,Buyer,2026-01-01,300,30,330,BDT,Book,2,100\n",
        encoding="utf-8",
    )
    data = extract_csv(str(csv_file))
    assert len(data["line_items"]) == 2
    assert data["subtotal"] == 300


def test_excel_combines_multiple_sheets_for_one_invoice(tmp_path):
    workbook = tmp_path / "multi_sheet.xlsx"
    with pd.ExcelWriter(workbook, engine="openpyxl") as writer:
        pd.DataFrame([{"invoice_number":"INV-MS", "supplier":"Sample Ltd", "customer":"Buyer", "subtotal":300, "tax":30, "total":330, "currency":"BDT", "description":"Pen", "quantity":2, "unit_price":50}]).to_excel(writer, sheet_name="HeaderAndItems", index=False)
        pd.DataFrame([{"invoice_number":"INV-MS", "description":"Book", "quantity":2, "unit_price":100}]).to_excel(writer, sheet_name="MoreItems", index=False)
    data = extract_excel(str(workbook))
    assert len(data["line_items"]) == 2
    assert set(data["_source_metadata"]["worksheets"]) == {"HeaderAndItems", "MoreItems"}


def test_corrupted_pdf_is_reported(tmp_path):
    broken = tmp_path / "broken.pdf"
    broken.write_text("not a PDF")
    with pytest.raises(ValueError, match="Unable to open PDF"):
        extract_pdf(str(broken))
