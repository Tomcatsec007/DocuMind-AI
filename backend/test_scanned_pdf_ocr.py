
import traceback

from backend.extractors.ocr_extractor import extract_scanned_pdf_text

pdf_path = "test_samples/scanned_invoice_4001.pdf"

try:
    result = extract_scanned_pdf_text(pdf_path)

    print("\nSCANNED PDF OCR RESULT")
    print("=" * 50)
    print("Filename:", result["filename"])
    print("Total pages:", result["total_pages"])

    for page in result["pages"]:
        print(f"\nPAGE {page['page_number']}")
        print("-" * 50)
        print(page["text"])

except Exception:
    print("\nFULL ERROR DETAILS")
    print("=" * 50)
    traceback.print_exc()
