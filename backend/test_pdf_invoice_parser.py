
from backend.extractors.pdf_extractor import extract_pdf
from backend.extractors.pdf_invoice_parser import parse_pdf_invoice


pdf_path = "test_samples/invoice_3001.pdf"

try:
    # Step 1: Extract raw PDF text
    pdf_result = extract_pdf(pdf_path)

    # Step 2: Convert raw text into invoice fields
    invoice = parse_pdf_invoice(
        pdf_result["full_text"]
    )

    print("\nSTRUCTURED PDF INVOICE")
    print("=" * 50)

    for field, value in invoice.items():
        print(f"{field}: {value}")

except Exception as error:
    print("PDF PARSING FAILED:", error)
