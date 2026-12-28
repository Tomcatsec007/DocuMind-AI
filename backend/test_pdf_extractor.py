
from backend.extractors.pdf_extractor import extract_pdf


pdf_path = "test_samples/invoice_3001.pdf"

try:
    result = extract_pdf(pdf_path)

    print("\nPDF EXTRACTION SUCCESSFUL")
    print("=" * 50)

    print("Filename:", result["filename"])
    print("Total pages:", result["total_pages"])

    print("\nEXTRACTED TEXT")
    print("=" * 50)

    print(result["full_text"])

except Exception as error:
    print("PDF EXTRACTION FAILED:", error)
