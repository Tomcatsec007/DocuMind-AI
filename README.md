# DocuMind AI
## AI-Powered Document Intelligence and Financial Verification

DocuMind AI is a full-stack assessment prototype for ingesting invoice documents, extracting structured information, validating financial values, detecting possible duplicates, and supporting human review. It includes a React/Vite frontend, FastAPI backend, SQLite persistence, OCR, deterministic parsers, and an optional local Ollama model integration. No cloud AI API key is required.

> **Implementation transparency:** CSV and Excel files use structured parsers. PDF and image files use digital-text extraction/OCR followed by an optional local Ollama model. If Ollama or its model is unavailable, the system explicitly falls back to deterministic parsing and records `rules_fallback` as the extraction method. Local semantic search requires the Ollama embedding model; it returns a clear service error rather than pretending keyword matching is semantic search.

## Features

### Document ingestion and extraction
- Multi-file upload for PDF, JPG/JPEG, PNG, TIFF, XLSX, XLS and CSV (20 MB per-file limit).
- Digital PDF text extraction and page-by-page OCR fallback for scanned or mixed PDFs.
- OCR for image files and multi-frame TIFF files using Tesseract.
- CSV and Excel parsing, including multiple line-item rows for a single invoice.
- Excel workbook parsing across non-empty worksheets when they refer to the same invoice.
- Clear errors for corrupt/empty files and unsupported or ambiguous multi-invoice workbooks.
- Missing invoice fields remain null; extraction does not invent values.
- CSV/Excel multi-row and multi-sheet files combine line items for one invoice; multiple distinct invoice numbers in a single file are rejected.

### Invoice verification and review
- Extract invoice number/date, supplier/customer, subtotal, tax, total, currency and available line items.
- Financial arithmetic validation and required-field checks.
- Duplicate detection using normalized invoice number and supplier.
- Manual correction followed by revalidation.
- Duplicate review decisions and processing event history.

### Search
- Keyword search by invoice number, supplier and customer.
- Optional local semantic search using Ollama embeddings (`nomic-embed-text`). This is available only when Ollama and the embedding model are running.

### Backend and frontend
- FastAPI REST API with OpenAPI/Swagger documentation.
- Synchronous processing and FastAPI background-task processing/retry.
- SQLite document, invoice, extracted-text, processing-error and processing-event persistence.
- React dashboard, multi-file upload, invoice results, correction, review and search interface.

## Technology
- Frontend: React, Vite, JavaScript
- Backend: Python, FastAPI, SQLAlchemy
- Database: SQLite
- Data extraction: pandas, openpyxl, xlrd, PyMuPDF
- OCR: Tesseract, pytesseract, Pillow
- Optional local AI: Ollama (Qwen 2.5 1.5B for extraction; nomic-embed-text for embeddings)
- Testing: pytest, FastAPI TestClient, httpx

## Project structure

```text
DocuMind-AI/
├── backend/
│   ├── ai/                 # Local Ollama extraction and embeddings
│   ├── extractors/         # CSV, Excel, PDF and OCR pipelines
│   ├── validators/         # Financial and duplicate validation
│   ├── main.py
│   ├── models.py
│   ├── database.py
│   ├── upload.py
│   └── processing.py
├── frontend/               # React/Vite application
├── evaluation/             # Labeled sample set and benchmark runner/results
├── tests/                  # Automated tests
├── test_samples/           # Synthetic assessment fixtures
├── .env.example
├── requirements.txt
├── README.md
├── ARCHITECTURE.md
├── DATABASE_SCHEMA.md
├── EVALUATION_REPORT.md
├── AI_DISCLOSURE.md
└── PROMPTS.md
```

## Requirements
- Python 3.10 or newer (tested here with Python 3.13).
- Node.js 22.18+ recommended for the current frontend toolchain.
- Tesseract OCR installed and available on PATH. On Windows, the common installer location is `C:\Program Files\Tesseract-OCR\tesseract.exe`.
- Ollama is optional. Without it, parser/OCR fallback remains available.

## Windows setup

### 1. Clone and create the Python environment

```powershell
git clone https://github.com/Tomcatsec007/DocuMind-AI.git
cd DocuMind-AI
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

### 2. Install and configure Tesseract

Install Tesseract OCR for Windows and confirm:

```powershell
tesseract --version
```

If it is not on PATH, set `TESSERACT_CMD` in `.env` to the full executable path.

### 3. Optional: enable local LLM extraction and semantic search

Install Ollama from https://ollama.com/download/windows, then run:

```powershell
ollama pull qwen2.5:1.5b
ollama pull nomic-embed-text
```

Keep Ollama running. The defaults are configured in `.env.example`. On an 8 GB RAM machine, local inference can be slow; close memory-heavy applications. The application still processes supported documents with its deterministic fallback if Ollama is unavailable.

### 4. Start the backend

From the project root, with `.venv` active:

```powershell
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8001 --reload
```

- API: http://127.0.0.1:8001
- Swagger: http://127.0.0.1:8001/docs
- Health: http://127.0.0.1:8001/health

### 5. Start the frontend

Open a second PowerShell terminal:

```powershell
cd frontend
npm ci
npm run dev
```

Open the Vite URL shown in the terminal (normally http://localhost:5173).

## API overview

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/documents/upload` | Upload one or more documents |
| GET | `/documents` | List documents and dashboard statistics |
| GET | `/documents/{document_id}` | Retrieve document metadata |
| POST | `/documents/{document_id}/process` | Process synchronously |
| POST | `/documents/{document_id}/process-async` | Schedule background processing |
| POST | `/documents/{document_id}/retry` | Retry eligible failed processing |
| GET | `/documents/{document_id}/result` | Retrieve extraction and validation result |
| GET | `/documents/{document_id}/events` | Retrieve processing event history |
| GET | `/invoices/search` | Keyword search |
| GET | `/invoices/search/semantic` | Local embedding semantic search (Ollama required) |
| PATCH | `/invoices/{document_id}/correct` | Correct invoice fields and revalidate |
| POST | `/invoices/{document_id}/review` | Save duplicate review decision |
| GET | `/invoice-reviews` | Retrieve saved review decisions |

Use `/docs` for the authoritative schemas and response details.

## Testing and evaluation

Run automated tests from the project root:

```powershell
pytest -q
```

Run the labeled sample benchmark:

```powershell
python evaluation/run_benchmark.py
```

The benchmark rewrites `evaluation/benchmark_results.json`. It evaluates only the six labeled sample files included with this assessment project. Results are not a claim of production accuracy or 1,000-page scalability. See `EVALUATION_REPORT.md` for measured results and limitations.

## Storage and configuration
- SQLite database: `storage/documind.db`
- Uploaded files: `storage/uploads/`
- Local settings: `.env` (ignored by Git)
- Never commit API keys, local databases, real customer documents or personal data.

## Known limitations and production considerations
- One uploaded CSV/Excel workbook is expected to represent one invoice. Multiple line rows and worksheets are combined only when they identify the same invoice; multiple distinct invoice numbers are rejected rather than merged.
- Ollama extraction and embeddings require the configured local models to be installed. If not available, PDF/image extraction uses deterministic rules; semantic search returns HTTP 503.
- Semantic search currently calculates embeddings at query time for a bounded set of recent records. A production deployment should persist vectors in a vector index and use batch embedding updates.
- FastAPI `BackgroundTasks` is suitable for this prototype but is not a durable distributed job queue. A production deployment should use a persistent worker system (for example Celery/RQ) with retries and monitoring.
- The benchmark is small and synthetic. It does not establish generalization to unseen invoice layouts, poor scans, 1,000-page throughput, or concurrent production traffic.
- Authentication/authorization, malware scanning, encrypted object storage, immutable audit logs, rate limiting and deployment hardening are not implemented. Do not deploy with confidential documents without these controls.

## AI/tool-use disclosure
See `AI_DISCLOSURE.md` and `PROMPTS.md`. The application can use local Ollama inference for PDF/image extraction and local embeddings for semantic search. Structured CSV/Excel extraction and financial validation are deterministic. AI-assisted development tools were used during implementation; the disclosure describes this accurately.
