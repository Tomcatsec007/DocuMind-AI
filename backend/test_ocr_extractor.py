
from backend.extractors.ocr_extractor import extract_image_text

image_path = "test_samples/invoice_4001.png"

try:
    result = extract_image_text(image_path)

    print("\nOCR EXTRACTION RESULT")
    print("=" * 50)
    print("Filename:", result["filename"])
    print("Image format:", result["image_format"])
    print("\nEXTRACTED TEXT")
    print("=" * 50)
    print(result["full_text"])

except Exception as error:
    print("OCR TEST FAILED:", error)
