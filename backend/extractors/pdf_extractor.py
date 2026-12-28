
from pathlib import Path

import pymupdf


def extract_pdf(file_path: str) -> dict:
    """
    Extract text and metadata from a digital PDF invoice.

    Supports multiple pages.
    This version does not perform OCR on scanned PDFs.
    """

    path = Path(file_path)

    # 1. Check whether the file exists
    if not path.exists():
        raise FileNotFoundError(
            f"PDF file not found: {file_path}"
        )

    if not path.is_file():
        raise ValueError("The provided path is not a file.")

    # 2. Open the PDF safely
    try:
        pdf_document = pymupdf.open(path)
    except Exception as error:
        raise ValueError(
            f"Unable to open PDF file: {error}"
        )

    try:
        # 3. Check whether the PDF contains pages
        if pdf_document.page_count == 0:
            raise ValueError("PDF file contains no pages.")

        extracted_pages = []
        full_text = []

        # 4. Extract text from every page
        for page_number, page in enumerate(
            pdf_document,
            start=1
        ):
            page_text = page.get_text("text").strip()

            extracted_pages.append({
                "page_number": page_number,
                "text": page_text
            })

            if page_text:
                full_text.append(page_text)

        combined_text = "\n\n".join(full_text)

        # 5. Check whether extractable text exists
        if not combined_text.strip():
            raise ValueError(
                "No extractable text found. "
                "This PDF may be scanned and require OCR."
            )

        # 6. Collect PDF metadata
        metadata = pdf_document.metadata or {}

        return {
            "filename": path.name,
            "total_pages": pdf_document.page_count,
            "metadata": {
                "title": metadata.get("title"),
                "author": metadata.get("author"),
                "creator": metadata.get("creator")
            },
            "pages": extracted_pages,
            "full_text": combined_text
        }

    finally:
        # 7. Always close the PDF
        pdf_document.close()
