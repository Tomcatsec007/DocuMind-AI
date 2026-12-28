from pathlib import Path
import shutil
import pytest
from backend.extractors.ocr_extractor import extract_image_text, extract_scanned_pdf_text

ROOT = Path(__file__).resolve().parents[1]

@pytest.mark.skipif(not shutil.which("tesseract"), reason="Tesseract executable is not installed")
def test_ocr_extracts_invoice_image():
    result = extract_image_text(str(ROOT / "test_samples/invoice_4001.png"))
    assert "INV-OCR-4001" in result["full_text"]

@pytest.mark.skipif(not shutil.which("tesseract"), reason="Tesseract executable is not installed")
def test_scanned_pdf_ocr_returns_page_text():
    result = extract_scanned_pdf_text(str(ROOT / "test_samples/scanned_invoice_4001.pdf"))
    assert result["total_pages"] >= 1
    assert result["full_text"].strip()
