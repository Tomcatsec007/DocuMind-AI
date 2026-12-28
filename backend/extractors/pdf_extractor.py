"""Digital and mixed PDF text extraction."""
from pathlib import Path
import pymupdf


def extract_pdf(file_path: str) -> dict:
    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"PDF file not found: {file_path}")
    try:
        doc = pymupdf.open(path)
    except Exception as exc:
        raise ValueError(f"Unable to open PDF file: {exc}") from exc
    try:
        if doc.page_count == 0:
            raise ValueError("PDF file contains no pages.")
        pages, texts = [], []
        for number, page in enumerate(doc, start=1):
            text = page.get_text("text").strip()
            pages.append({"page_number": number, "text": text, "method": "digital_pdf" if text else "ocr_required"})
            if text:
                texts.append(text)
        meta = doc.metadata or {}
        return {"filename": path.name, "total_pages": doc.page_count,
                "metadata": {"title": meta.get("title"), "author": meta.get("author"), "creator": meta.get("creator")},
                "pages": pages, "full_text": "\n\n".join(texts)}
    finally:
        doc.close()
