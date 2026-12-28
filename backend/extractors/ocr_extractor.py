"""Portable OCR helpers for raster images and scanned/mixed PDFs."""
from pathlib import Path
import os
import shutil
import pytesseract
from PIL import Image, ImageOps, ImageFilter


def _configure_tesseract():
    configured = os.getenv("TESSERACT_CMD")
    if configured:
        pytesseract.pytesseract.tesseract_cmd = configured
    elif shutil.which("tesseract"):
        pytesseract.pytesseract.tesseract_cmd = shutil.which("tesseract")
    elif os.name == "nt":
        candidate = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
        if Path(candidate).is_file():
            pytesseract.pytesseract.tesseract_cmd = candidate


def _ocr(image):
    _configure_tesseract()
    image = ImageOps.exif_transpose(image).convert("RGB")
    image = ImageOps.grayscale(image)
    image = ImageOps.autocontrast(image)
    image = image.filter(ImageFilter.SHARPEN)
    return pytesseract.image_to_string(image, lang=os.getenv("TESSERACT_LANG", "eng"), config="--psm 6").strip()


def extract_image_text(file_path: str) -> dict:
    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"File not found: {file_path}")
    try:
        with Image.open(path) as source:
            image_format = source.format
            # OCR every frame/page of TIFF; regular image files have one frame.
            pages = []
            for index in range(getattr(source, "n_frames", 1)):
                source.seek(index)
                pages.append({"page_number": index + 1, "text": _ocr(source.copy())})
        return {"filename": path.name, "image_format": image_format, "pages": pages, "full_text": "\n\n".join(p["text"] for p in pages if p["text"])}
    except Exception as exc:
        raise ValueError(f"Image OCR failed: {exc}") from exc


def extract_scanned_pdf_text(file_path: str) -> dict:
    import pymupdf
    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"File not found: {file_path}")
    try:
        doc = pymupdf.open(path)
        pages, texts = [], []
        try:
            for number, page in enumerate(doc, start=1):
                # Prefer embedded text, OCR only pages with little/no text.
                text = page.get_text("text").strip()
                method = "digital_pdf"
                if len(text) < 20:
                    pix = page.get_pixmap(matrix=pymupdf.Matrix(2, 2), alpha=False)
                    image = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                    text = _ocr(image)
                    method = "ocr"
                pages.append({"page_number": number, "text": text, "method": method})
                if text:
                    texts.append(text)
        finally:
            doc.close()
        if not pages:
            raise ValueError("PDF contains no pages.")
        return {"filename": path.name, "total_pages": len(pages), "pages": pages, "full_text": "\n\n".join(texts)}
    except Exception as exc:
        raise ValueError(f"PDF text/OCR extraction failed: {exc}") from exc
