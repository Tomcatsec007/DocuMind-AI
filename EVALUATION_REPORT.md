# DocuMind AI — Evaluation Report

## 1. Scope and methodology

This report records reproducible tests against the synthetic sample invoices included in `test_samples/`. It is an assessment prototype evaluation, not a production benchmark. The labeled benchmark is defined in `evaluation/labeled_invoices.json` and can be rerun with:

```powershell
python evaluation/run_benchmark.py
```

The script writes `evaluation/benchmark_results.json` with per-file processing time, extraction method, exact-match fields, success/failure rate and limitations. The sample set contains three CSV invoices, one XLSX workbook, one digital PDF and one OCR image. The benchmark compares eight labeled invoice fields per file (48 field comparisons total).

## 2. Measured sample benchmark

Latest recorded run in the development execution environment:

| Metric | Measured result |
|---|---:|
| Labeled documents | 6 |
| Documents processed | 6 / 6 |
| Document success rate | 100% (6/6) |
| Document failure rate | 0% (0/6) |
| Field exact-match accuracy | 100% (48/48) |
| Mean processing time | 0.090 seconds/document |
| Tesseract version | 5.5.0 |
| Extraction methods | 3 CSV parser, 1 Excel parser, 2 deterministic fallback (PDF/image) |

The measured result is in `evaluation/benchmark_results.json`. Timing was recorded in the environment running the benchmark and should not be interpreted as the user's Windows-machine performance or a production throughput guarantee. The local Ollama model was not running during this benchmark; PDF/image rows used the documented deterministic fallback. Thus, these numbers evaluate the fixture parser/OCR path, not LLM extraction quality.

## 3. Automated tests

Command:

```powershell
pytest -q
```

Latest result: **19 passed**.

Coverage includes:
- CSV field extraction and missing-value handling.
- Multiple line-item rows for a single CSV invoice.
- XLSX extraction and multi-worksheet line-item aggregation.
- Digital PDF extraction and corrupt-PDF error handling.
- Financial total mismatch detection.
- Corrupt workbook handling.
- Local model output defaults and null handling for missing fields.
- API upload, synchronous processing, result retrieval, keyword and mocked-embedding semantic search, processing event retrieval, manual correction/revalidation, duplicate detection/review and corrupt-file failure handling.
- Image and scanned-PDF OCR when Tesseract is installed (tests skip automatically if the executable is unavailable).

## 4. Failure and validation behavior

- Empty uploads are rejected.
- Unsupported file extensions are rejected.
- Each uploaded file is limited to 20 MB.
- Corrupt/empty spreadsheet and invalid PDF input return explicit processing errors.
- Missing invoice fields remain null and are surfaced by financial validation.
- A total that does not equal subtotal plus tax is rejected by validation.
- Multiple invoice numbers in one CSV/workbook are rejected instead of being silently merged.
- OCR errors and local model unavailability are surfaced in processing event metadata; deterministic parser fallback remains available for PDF/image extraction.

## 5. Local AI evaluation status

Local Ollama extraction is implemented but was not evaluated with a running local model in this benchmark. To test it, install Ollama, pull `qwen2.5:1.5b`, configure `.env`, and process a PDF/image fixture. Local semantic search requires `nomic-embed-text`. When Ollama is unavailable, the app records `rules_fallback` for extraction and semantic search returns HTTP 503. No local model accuracy claim is made in this report.

## 6. Known gaps and limitations

- Six synthetic documents are too few to establish robust generalization or statistical confidence.
- The benchmark does not test a 1,000-page corpus, concurrent load, throughput under sustained load, or large batch behavior.
- Arbitrary invoice layouts and poor-quality scans may require manual correction or parser tuning. The deterministic PDF parser currently recognizes a limited labeled layout and may not extract every line item from arbitrary PDFs.
- The data model supports one invoice per uploaded document; files containing multiple distinct invoice numbers are rejected.
- `.xls` support depends on the `xlrd` package installed from `requirements.txt`; the provided benchmark fixture is `.xlsx`.
- Semantic embeddings are generated at query time for up to 500 recent invoices; a production system should persist vectors and use a vector index.
- FastAPI background tasks are not durable across process restarts and are not a distributed job queue.
- Authentication, role-based access, malware scanning, encrypted storage, rate limiting and production monitoring are not implemented.
- The frontend production build must be verified on the target Windows machine with `npm ci` and `npm run build`; this execution environment did not complete npm dependency installation, so no frontend build-success claim is made here.

## 7. Conclusion

The tested prototype demonstrates multi-format invoice ingestion, structured extraction, OCR, financial validation, duplicate review, persistence, API workflows, keyword search and an optional local semantic-search integration. The results establish functionality on the included synthetic fixtures only. Production readiness and the assessment's large-scale performance expectations require a larger representative labeled dataset, load testing, durable job workers and security controls.
