# DocuMind AI — Evaluation Report

## 1. Purpose
This report summarizes functional checks performed on the DocuMind AI prototype. It records observed outcomes and does not invent extraction-accuracy, precision, recall, or throughput metrics.

## 2. Test environment

| Item | Environment |
|---|---|
| OS | Windows 10 |
| Python | 3.13.5 |
| Backend | FastAPI, Uvicorn |
| Frontend | React, Vite |
| Database | SQLite |
| OCR | Tesseract OCR 5.5.6 |
| Hardware | Intel Core i5-12400, 8 GB RAM, Intel UHD Graphics 730 |
| Backend URL | `http://127.0.0.1:8001` |
| Frontend URL | `http://localhost:5173/` |

The current parser- and OCR-based implementation does not require a GPU.

## 3. Functional test results

| ID | Area | Test | Observed result |
|---|---|---|---|
| T01 | CSV | Extract fields from CSV invoice samples | Passed |
| T02 | Excel | Exercise spreadsheet extraction | Tested during development |
| T03 | Digital PDF | Extract invoice information from digital PDF | Tested during development |
| T04 | Image OCR | Extract information from PNG image | Passed |
| T05 | Scanned PDF OCR | Process scanned PDF through OCR | Passed |
| T06 | Financial validation | Validate consistent invoice totals | Passed for tested samples |
| T07 | Financial validation | Validate intentionally inconsistent invoice | Correctly reported validation failure |
| T08 | Missing data | Process CSV with missing subtotal | Validation failure returned without HTTP 500 |
| T09 | Duplicate detection | Match normalized supplier names, including Ltd/Limited variation | Passed |
| T10 | Upload/persistence | Upload CSV invoices and verify database records | Passed |
| T11 | Search | Search using invoice number, supplier, and customer | Passed for tested record |
| T12 | Correction | Correct subtotal and revalidate invoice | Passed; corrected test invoice validated |
| T13 | Review API | Save duplicate-review decision | Passed |
| T14 | Review history | Retrieve saved review decision | Passed |
| T15 | Frontend build | Run `npm run build` | Passed |
| T16 | Frontend workflows | Verify dashboard, upload, correction, search, and review workflows | User confirmed these workflows work correctly |

### Example correction check
A test invoice was corrected to subtotal 1000, tax 150, and total 1150 BDT. The validator returned a passed result for this corrected test record.

### Example duplicate normalization check
The duplicate detector matched the same invoice number and supplier when one supplier name used “Limited” and the other used “Ltd”. This demonstrates the tested normalization case, not comprehensive duplicate-detection accuracy.

## 4. Production build
The frontend production build completed successfully using:

```powershell
npm run build
```

The verified output included Vite transforming 17 modules and generating the `dist/index.html`, CSS, and JavaScript assets with a successful build result.

## 5. What the tests demonstrate
The tested prototype can ingest and persist supported test documents, extract invoice information from tested structured and OCR-based samples, validate arithmetic and required fields, flag tested duplicate cases, support manual correction and revalidation, save/retrieve duplicate-review decisions, and provide frontend workflows for upload, results, search, and review.

These are functional observations from a limited development test set, not a statistically representative accuracy evaluation.

## 6. Known limitations and risks
1. Rule-based parsing may not generalize to every supplier invoice layout.
2. OCR quality can decline with blurry, skewed, low-resolution, or noisy scans.
3. The current version does not implement LLM-based invoice extraction.
4. Do not claim embedding-based semantic search or vector database functionality unless separately implemented and verified.
5. Duplicate detection may produce false positives or miss differently formatted records.
6. Ambiguous or inconsistent financial documents require human verification.
7. Review decisions are stored as a per-document record that can be updated; this is not an immutable audit trail.
8. Authentication, authorization, secure deployment, malware scanning, audit logging, and monitoring require further work.

## 7. Future improvements
- Evaluate on a larger labeled invoice dataset covering multiple vendors and layouts.
- Measure field-level extraction accuracy and OCR quality on a held-out test set.
- Add confidence scores and field-level provenance.
- Improve layout-aware extraction and support additional invoice formats.
- Consider optional LLM-assisted extraction with schema validation and human verification.
- Add an immutable audit trail for review and correction events.
- Expand automated API, integration, and frontend tests.
- Add authentication, access controls, and production deployment safeguards.

## 8. Conclusion
The prototype demonstrates an end-to-end invoice workflow covering document upload, format-specific extraction, OCR, financial validation, duplicate flagging, manual correction, search, and duplicate-review decisions. The observed functional tests and successful frontend production build provide evidence of working prototype behavior. Broader accuracy and production-readiness claims require additional datasets, measurements, and security work.
