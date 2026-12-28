"""Run the small, explicitly labeled demonstration benchmark."""
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import json
import time
from backend.extractors.csv_extractor import extract_csv
from backend.extractors.excel_extractor import extract_excel
from backend.extractors.ocr_extractor import extract_image_text, extract_scanned_pdf_text
from backend.ai.extraction import extract_invoice
from backend.validators.financial_validator import validate_invoice

LABELS = json.loads((ROOT / "evaluation/labeled_invoices.json").read_text(encoding="utf-8"))
FIELDS = ["invoice_number", "invoice_date", "supplier", "customer", "subtotal", "tax", "total", "currency"]

def extract(path: Path):
    suffix = path.suffix.lower()
    if suffix == ".csv":
        return extract_csv(str(path)), "csv_parser"
    if suffix in {".xlsx", ".xls"}:
        return extract_excel(str(path)), "excel_parser"
    if suffix == ".pdf":
        text = extract_scanned_pdf_text(str(path))["full_text"]
        data, method, _ = extract_invoice(text)
        return data, method
    if suffix in {".png", ".jpg", ".jpeg", ".tif", ".tiff"}:
        text = extract_image_text(str(path))["full_text"]
        data, method, _ = extract_invoice(text)
        return data, method
    raise ValueError(f"Unsupported benchmark file: {path}")

def equal(actual, expected):
    if isinstance(expected, (int, float)):
        try: return abs(float(actual) - float(expected)) <= 0.01
        except (TypeError, ValueError): return False
    return str(actual or "").strip() == str(expected or "").strip()

def main():
    total_fields = correct_fields = successful_docs = 0
    timings, methods, rows = [], {}, []
    for item in LABELS:
        path = ROOT / item["file"]
        start = time.perf_counter()
        try:
            data, method = extract(path)
            elapsed = time.perf_counter() - start
            timings.append(elapsed)
            methods[method] = methods.get(method, 0) + 1
            matches = sum(equal(data.get(k), v) for k, v in item["fields"].items())
            count = len(item["fields"])
            total_fields += count
            correct_fields += matches
            successful_docs += 1
            rows.append({"file": item["file"], "status": "processed", "field_accuracy": round(matches/count, 4), "seconds": round(elapsed, 3), "method": method})
        except Exception as exc:
            rows.append({"file": item["file"], "status": "failed", "error": str(exc)})
            total_fields += len(item["fields"])
    report = {
        "dataset_size": len(LABELS),
        "documents_processed": successful_docs,
        "document_success_rate": round(successful_docs/len(LABELS), 4),
        "document_failure_rate": round((len(LABELS)-successful_docs)/len(LABELS), 4),
        "field_exact_match_accuracy": round(correct_fields/total_fields, 4) if total_fields else 0,
        "fields_correct": correct_fields,
        "fields_total": total_fields,
        "average_processing_seconds": round(sum(timings)/len(timings), 3) if timings else None,
        "processing_methods": methods,
        "results": rows,
        "limitations": ["Small project-provided labeled sample; not statistically representative.", "OCR score depends on the installed Tesseract version and machine.", "No 1,000-page throughput or concurrency claim is made.", "Local Ollama model is optional; rules fallback is recorded when Ollama is unavailable."]
    }
    output = ROOT / "evaluation/benchmark_results.json"
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    print(f"\nSaved: {output}")

if __name__ == "__main__": main()
