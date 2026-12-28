# DocuMind AI
### Intelligent Document Processing and Financial Verification Platform

DocuMind AI is a full-stack document processing and financial verification platform designed to automate invoice ingestion, structured data extraction, financial validation, duplicate detection, and human review.

The platform combines a React frontend, FastAPI backend, SQLite database, OCR technology, deterministic extraction pipelines, and optional local Large Language Model (LLM) integration.

It aims to reduce manual invoice processing effort while improving data consistency, financial verification, and document traceability.

---

## Key Features

### 1. Document Ingestion and Extraction
- Upload invoice documents through the web interface.
- Support for PDF, PNG, JPG/JPEG, TIFF, CSV, XLSX, and XLS files.
- Extract text from digital PDFs.
- Apply OCR to scanned PDFs and images using Tesseract.
- Process multi-page and mixed-content PDF documents.
- Extract structured invoice information from CSV and Excel files.
- Handle multiple line items and supported multi-sheet workbooks.
- Detect unsupported, empty, or corrupted documents.

### 2. Financial Verification
- Extract invoice numbers, dates, suppliers, customers, and currencies.
- Extract subtotal, tax, total, and available line-item information.
- Validate financial calculations.
- Identify missing required fields.
- Detect potential duplicate invoices.
- Flag inconsistencies for human verification.

### 3. Human Review and Correction
- Review extracted invoice information.
- Correct inaccurate or incomplete fields.
- Save manual corrections.
- Revalidate corrected invoice information.
- Review duplicate detection results.
- Maintain document processing event history.

### 4. Invoice Search
- Search invoices using invoice numbers.
- Search by supplier and customer information.
- Optional semantic search using local Ollama embeddings.
- Return a clear service error when the required embedding service is unavailable.

### 5. Optional Local AI Integration
DocuMind AI supports optional local LLM integration through Ollama.

Configured models:
- Qwen 2.5 1.5B — optional invoice field extraction.
- nomic-embed-text — optional semantic search embeddings.

The application does not require an external cloud AI API.

When Ollama is unavailable, PDF/image extraction falls back to deterministic parsing. CSV and Excel extraction use structured parsing pipelines independently of Ollama.

---

## Current Demonstration Configuration

The application is currently demonstrated without Ollama because the development machine has insufficient available disk space for the optional model runtime.

The following capabilities have been demonstrated without Ollama:

- CSV and Excel extraction
- PDF and OCR-based extraction
- Financial validation
- Duplicate detection
- Manual review and correction
- Invoice keyword search

LLM-assisted extraction and embedding-based semantic search are optional integrations and have not been demonstrated in the current environment.

This distinction is intentional: the project separates deterministic processing from optional generative AI functionality.

---

## System Architecture

```text
                 React Frontend
                       |
                       |
                  REST API
                       |
                 FastAPI Backend
                       |
          +------------+------------+
          |            |            |
      Document      Extraction    Validation
      Processing     Pipeline      Engine
          |            |            |
          |       +----+----+       |
          |       |         |       |
          |     OCR      Structured |
          |   Extraction  Parsing   |
          |       |         |       |
          |       +----+----+       |
          |            |            |
          +------------+------------+
                       |
                Optional Ollama
                 Local AI Layer
                       |
                 SQLite Database
                       |
                Human Review
```

### Processing Workflow

1. A user uploads an invoice document.
2. The backend stores the document and its metadata.
3. The appropriate extraction pipeline processes the uploaded file.
4. Extracted information is structured into invoice fields.
5. Financial validation checks the extracted information.
6. Duplicate detection identifies potential duplicate invoices.
7. Processing results and relevant events are stored.
8. Users can review and correct extracted information through the frontend.

---

## Technology Stack

| Component | Technologies |
|---|---|
| Frontend | React, Vite, JavaScript |
| Backend | Python, FastAPI |
| Database | SQLite, SQLAlchemy |
| Data Processing | Pandas, OpenPyXL, xlrd |
| PDF Processing | PyMuPDF |
| OCR | Tesseract, Pytesseract, Pillow |
| Optional AI | Ollama, Qwen 2.5, nomic-embed-text |
| API Documentation | OpenAPI, Swagger |
| Testing | Pytest, FastAPI TestClient |

---

## Project Structure

```text
DocuMind-AI/
│
├── backend/
│   ├── ai/
│   │   ├── extraction.py
│   │   └── local_ollama.py
│   │
│   ├── extractors/
│   │   ├── csv_extractor.py
│   │   ├── excel_extractor.py
│   │   ├── ocr_extractor.py
│   │   ├── pdf_extractor.py
│   │   └── pdf_invoice_parser.py
│   │
│   ├── validators/
│   │   ├── financial_validator.py
│   │   └── duplicate_validator.py
│   │
│   ├── database.py
│   ├── models.py
│   ├── main.py
│   ├── upload.py
│   └── processing.py
│
├── frontend/
│   └── src/
│       ├── App.jsx
│       └── services/
│           └── api.js
│
├── evaluation/
│   ├── labeled_invoices.json
│   ├── benchmark_results.json
│   └── run_benchmark.py
│
├── tests/
│   ├── test_api.py
│   ├── test_extractors.py
│   ├── test_local_ai.py
│   └── test_ocr.py
│
├── test_samples/
│
├── storage/
│
├── AI_DISCLOSURE.md
├── ARCHITECTURE.md
├── DATABASE_SCHEMA.md
├── EVALUATION_REPORT.md
├── PROMPTS.md
├── requirements.txt
├── pytest.ini
└── README.md
```

---

## Installation and Setup

### Prerequisites

- Python 3.10 or newer
- Node.js 22.18 or newer
- npm
- Tesseract OCR

Ollama is optional.

### 1. Clone the Repository

```bash
git clone https://github.com/Tomcatsec007/DocuMind-AI.git

cd DocuMind-AI
```

### 2. Set Up the Backend

Create a Python virtual environment:

```powershell
python -m venv .venv
```

Activate it:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
pip install -r requirements.txt
```

### 3. Configure Environment Variables

Create a local environment file:

```powershell
Copy-Item .env.example .env
```

The default configuration supports optional Ollama integration and deterministic fallback processing.

Ollama is not required for the core application.

### 4. Install Tesseract OCR

Install Tesseract OCR and ensure it is available through the system PATH.

Verify the installation:

```powershell
tesseract --version
```

### 5. Start the Backend

From the project root:

```powershell
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8001 --reload
```

Backend:

http://127.0.0.1:8001

Swagger documentation:

http://127.0.0.1:8001/docs

Health check:

http://127.0.0.1:8001/health

### 6. Set Up the Frontend

Open another terminal:

```powershell
cd frontend
```

Install dependencies:

```powershell
npm ci
```

Start the development server:

```powershell
npm run dev
```

Open the URL displayed in the terminal, normally:

http://localhost:5173/

---

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/documents/upload` | Upload documents |
| GET | `/documents` | List documents |
| GET | `/documents/{document_id}` | Retrieve document details |
| POST | `/documents/{document_id}/process` | Process a document |
| POST | `/documents/{document_id}/process-async` | Schedule background processing |
| POST | `/documents/{document_id}/retry` | Retry document processing |
| GET | `/documents/{document_id}/result` | Retrieve extraction results |
| GET | `/documents/{document_id}/events` | Retrieve processing events |
| GET | `/invoices/search` | Search invoices |
| GET | `/invoices/search/semantic` | Optional semantic search |
| PATCH | `/invoices/{document_id}/correct` | Correct invoice information |
| POST | `/invoices/{document_id}/review` | Save review decisions |
| GET | `/invoice-reviews` | Retrieve review decisions |

For complete request and response schemas, use the Swagger documentation.

---

## Testing

Run the automated test suite from the project root:

```powershell
python -m pytest -q
```

The current development environment has successfully completed:

```text
19 passed
```

The test suite covers backend API functionality, extraction pipelines, OCR processing, and local AI integration behavior.

### Evaluation Benchmark

Run the labeled sample evaluation:

```powershell
python evaluation/run_benchmark.py
```

The benchmark evaluates the six synthetic invoice samples included in the repository.

Results are stored in:

```text
evaluation/benchmark_results.json
```

The sample evaluation is intended to provide a reproducible development check. It does not establish production-level accuracy, generalization to unseen invoice layouts, or scalability to 1,000 PDF pages.

---

## AI and Development Disclosure

AI-assisted development tools were used to support architecture discussions, code review, implementation, debugging, test creation, and documentation preparation.

Runtime AI functionality is optional and separate from deterministic extraction and financial validation.

For additional details, see:

- `AI_DISCLOSURE.md`
- `PROMPTS.md`

---

## Limitations and Future Improvements

The current implementation is an assessment prototype rather than a production-hardened financial processing system.

Potential future improvements include:

- Persistent vector storage for semantic search.
- Background processing through a durable distributed job queue.
- Improved extraction generalization across diverse invoice layouts.
- Large-scale PDF processing and performance evaluation.
- Authentication and role-based authorization.
- Encrypted document storage.
- Malware scanning and secure file handling.
- Immutable audit logging.
- Monitoring, observability, and deployment hardening.

---

## Repository

**GitHub:** https://github.com/Tomcatsec007/DocuMind-AI

---

## Project Goal

DocuMind AI demonstrates an end-to-end approach to intelligent document processing by combining structured extraction, OCR, financial verification, duplicate detection, human-in-the-loop correction, and optional local AI integration.

The project emphasizes reliable data processing, transparent AI usage, and human oversight in financial document workflows.