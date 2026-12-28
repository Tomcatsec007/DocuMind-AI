
from pathlib import Path

import pytesseract
from PIL import Image, ImageOps, ImageFilter


# Windows Tesseract executable
pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)


def extract_image_text(file_path: str) -> dict:
    """
    Extract text from JPG, JPEG, PNG and TIFF images using Tesseract OCR.
    """

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    if not path.is_file():
        raise ValueError("The provided path is not a file.")

    try:
        with Image.open(path) as image:
            # Normalize image format
            image = ImageOps.exif_transpose(image)
            image = image.convert("RGB")

            # Basic preprocessing
            image = ImageOps.grayscale(image)
            image = ImageOps.autocontrast(image)
            image = image.filter(ImageFilter.SHARPEN)

            # OCR
            extracted_text = pytesseract.image_to_string(
                image,
                lang="eng",
                config="--psm 6"
            )

            return {
                "filename": path.name,
                "image_format": Image.open(path).format,
                "full_text": extracted_text.strip()
            }

    except Exception as error:
        raise ValueError(
            f"Image OCR failed: {str(error)}"
        ) from error


def extract_scanned_pdf_text(file_path: str) -> dict:
    """
    Extract text from scanned PDF pages using PyMuPDF and Tesseract.
    """

    import pymupdf

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    try:
        pdf_document = pymupdf.open(path)

        if pdf_document.page_count == 0:
            raise ValueError("PDF contains no pages.")

        extracted_pages = []
        full_text = []

        for page_number, page in enumerate(pdf_document, start=1):

            # Render PDF page as image
            pixmap = page.get_pixmap(
                matrix=pymupdf.Matrix(2, 2),
                alpha=False
            )

            image = Image.frombytes(
                "RGB",
                [pixmap.width, pixmap.height],
                pixmap.samples
            )

            image = ImageOps.grayscale(image)
            image = ImageOps.autocontrast(image)

            # OCR page
            page_text = pytesseract.image_to_string(
                image,
                lang="eng",
                config="--psm 6"
            ).strip()

            extracted_pages.append({
                "page_number": page_number,
                "text": page_text
            })

            if page_text:
                full_text.append(page_text)

        pdf_document.close()

        return {
            "filename": path.name,
            "total_pages": len(extracted_pages),
            "pages": extracted_pages,
            "full_text": "\n\n".join(full_text)
        }

    except Exception as error:
        raise ValueError(
            f"Scanned PDF OCR failed: {str(error)}"
        ) from error
