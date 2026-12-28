# DocuMind AI
## Intelligent Document Processing and Financial Verification Platform

DocuMind AI is an assessment prototype for uploading invoice documents, extracting structured invoice information, validating financial calculations, identifying potential duplicates, and supporting human review and correction.

## Features
- Upload invoice documents through a FastAPI backend.
- Extract information from CSV, Excel, digital PDF, images, and scanned PDFs using format-specific parsers and OCR.
- Validate available required fields and financial arithmetic.
- Identify potential duplicates using normalized invoice number and supplier information.
- Manually correct invoice fields and revalidate.
- Search processed invoice records.
- Save and retrieve duplicate-review decisions.
- Persist document, invoice, validation, and review information in SQLite.

**Important:** The current extraction pipeline uses deterministic parsing and OCR. It does not currently implement LLM-based invoice extraction.

## Technology
- Frontend: React, Vite, JavaScript, CSS
- Backend: Python, FastAPI, Uvicorn
- Database: SQLite, SQLAlchemy
- Extraction: Pandas, OpenPyXL, PyMuPDF
- OCR: Tesseract OCR, pytesseract, Pillow
- API documentation: FastAPI OpenAPI / Swagger UI

## Main project structure
```text
DocuMind-AI/
├── backend/
│   ├── extractors/
│   │   ├── csv_extractor.py
│   │   ├── excel_extractor.py
│   │   ├── pdf_extractor.py
│   │   ├── pdf_invoice_parser.py
│   │   └── ocr_extractor.py
│   ├── validators/
│   │   ├── financial_validator.py
│   │   └── duplicate_validator.py
│   ├── main.py
│   ├── upload.py
│   ├── processing.py
│   ├── database.py
│   └── models.py
├── frontend/
│   └── src/
├── storage/
│   └── uploads/
├── test_samples/
├── README.md
├── ARCHITECTURE.md
└── EVALUATION_REPORT.md
```

## Requirements
- Python 3.10+ (developed and tested with Python 3.13.5)
- Node.js and npm
- Tesseract OCR installed and available to the backend
- Git (recommended)

## Setup

### 1. Clone
```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd DocuMind-AI
```
Replace the placeholder with your actual repository URL.

### 2. Create a Python environment (Windows PowerShell)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Install backend dependencies
If `requirements.txt` exists:
```powershell
pip install -r requirements.txt
```
Otherwise install the dependencies used by this implementation:
```powershell
pip install fastapi uvicorn python-multipart sqlalchemy pandas openpyxl pymupdf pytesseract pillow
```
Install Tesseract OCR separately and ensure its executable is on PATH. Configure its executable path in the OCR code if it is installed in a non-standard location.

### 4. Run the backend
From the project root:
```powershell
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8001 --reload
```
Backend: `http://127.0.0.1:8001`
Swagger UI: `http://127.0.0.1:8001/docs`

### 5. Run the frontend
In a second terminal:
```powershell
cd frontend
npm install
npm run dev
```
Open the local Vite URL shown in the terminal (normally `http://localhost:5173/`).

## Typical workflow
1. Upload invoice documents from the dashboard.
2. The backend stores the files and creates document records.
3. A format-specific extractor reads structured data or uses OCR for image/scanned content.
4. Financial validation checks available required fields and arithmetic relationships.
5. Duplicate detection flags potential matches for review.
6. Users inspect extracted information and validation findings.
7. Users can correct fields and submit the invoice for revalidation.
8. Users can save duplicate-review decisions and view saved review records.
9. Users can search processed invoice records.

## API
The backend provides operations for upload, document listing/status, invoice result retrieval, search, correction, eligible retry, and duplicate review. Consult the running Swagger UI at `/docs` for the exact routes and schemas.

Known review routes:
- `POST /invoices/{document_id}/review` — save a duplicate-review decision.
- `GET /invoice-reviews` — retrieve saved review decisions.

## Storage
- SQLite database: `storage/documind.db`
- Uploaded files: `storage/uploads/`

Do not commit real customer invoices, credentials, API keys, or sensitive data to a public repository.

## Known limitations
- Extraction is parser- and OCR-based, not LLM-based.
- OCR quality depends on image resolution, scan quality, orientation, and document layout.
- Unrecognized invoice layouts may need manual correction or additional parser rules.
- Duplicate detection is a heuristic review signal, not proof of fraud.
- Describe search only according to the implemented database search logic; do not claim vector-based semantic search unless separately implemented and verified.
- Review decisions are maintained as a per-document saved record, not an append-only audit log.
- Authentication, authorization, production deployment hardening, and large-scale asynchronous processing need further work.

## AI/tool-use disclosure
The current invoice extraction implementation uses deterministic parsing and OCR; it does not currently integrate a generative AI model for invoice extraction. Disclose any AI-assisted development tools used according to the assessment instructions.

## License
Add the license required by the assessment or project owner. Do not imply a license has been selected if it has not.
