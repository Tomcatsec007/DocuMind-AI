# DocuMind AI — Architecture

## 1. System overview

DocuMind AI is a local-first document intelligence prototype. A React/Vite browser application communicates with a FastAPI service. The service stores uploaded files, extracts invoice information, validates financial values, detects potential duplicates, and persists results in SQLite. Local Ollama inference is optional and no cloud AI API is required.

## 2. Component architecture

```mermaid
flowchart TD
    U[User] --> FE[React + Vite]
    FE --> API[FastAPI REST API]
    API --> ING[Upload / File Validation]
    ING --> FS[(Local Upload Storage)]
    ING --> JOB[Processing Coordinator]
    JOB --> ROUTE{File Type}
    ROUTE --> CSV[CSV Parser]
    ROUTE --> XLS[Excel Parser: XLSX/XLS]
    ROUTE --> PDF[PDF Text Extraction]
    ROUTE --> OCR[Image / Scanned Page OCR]
    CSV --> STRUCT[Structured Invoice Data]
    XLS --> STRUCT
    PDF --> TEXT[Extracted Text]
    OCR --> TEXT
    TEXT --> LOCAL[Optional Local Ollama LLM]
    LOCAL -->|Unavailable| RULES[Deterministic Parser Fallback]
    LOCAL --> STRUCT
    RULES --> STRUCT
    STRUCT --> VAL[Financial Validator]
    STRUCT --> DUP[Duplicate Detector]
    VAL --> DB[(SQLite)]
    DUP --> DB
    JOB --> EVT[Processing Event History]
    EVT --> DB
    FE --> SEARCH[Keyword / Local Semantic Search]
    SEARCH --> DB
    SEARCH --> OLLAMA[Ollama Embedding Model]
```

## 3. Processing sequence

```mermaid
sequenceDiagram
    participant User
    participant UI as React UI
    participant API as FastAPI
    participant Extractor
    participant AI as Local Ollama (optional)
    participant DB as SQLite
    User->>UI: Select multiple documents
    UI->>API: POST /documents/upload
    API->>DB: Save document metadata + uploaded event
    API-->>UI: Document IDs
    UI->>API: POST /documents/{id}/process or process-async
    API->>Extractor: Parse structured data / extract text / OCR
    Extractor->>AI: Request local JSON extraction (PDF/image only)
    AI-->>Extractor: Structured JSON, or fallback on unavailable model
    Extractor->>DB: Persist extracted text and extraction event
    Extractor->>DB: Persist invoice + validation + duplicate result
    API-->>UI: Processing result/status
    User->>UI: Correct invoice fields
    UI->>API: PATCH /invoices/{id}/correct
    API->>DB: Update, revalidate and record event
```

## 4. Extraction strategy

- CSV: pandas-based structured parser. Multiple rows are treated as line items for one invoice. Multiple invoice numbers in one CSV are rejected.
- XLSX/XLS: pandas-based workbook parser. Non-empty sheets are combined for one invoice; line items can span rows/sheets. Multiple distinct invoice numbers are rejected. `.xls` requires `xlrd`.
- PDF: PyMuPDF extracts digital text page by page. Pages with insufficient embedded text are rendered and passed through Tesseract OCR.
- Images/TIFF: Pillow preprocessing followed by Tesseract OCR. Multi-frame TIFF files are processed frame by frame.
- PDF/image text can be sent to a local Ollama model with a JSON schema and instructions to preserve unknown values as null. If the model is unavailable or output is invalid, deterministic parsing is used and the method is recorded as `rules_fallback`.

## 5. Data model

The SQLAlchemy schema is documented in `DATABASE_SCHEMA.md`.

- `documents`: file metadata, lifecycle state, extracted text and processing error.
- `invoices`: extracted fields, line items, validation result, duplicate information and extraction method.
- `processing_events`: timestamped upload, extraction, validation, failure, retry and correction events.
- `invoice_reviews`: saved duplicate review decision (one current decision per document; not append-only history).

## 6. Search

- Keyword search uses SQL `LIKE` matching on invoice number, supplier and customer.
- Semantic search calls a local Ollama embedding model and ranks recent invoices by cosine similarity. It is optional and returns HTTP 503 when Ollama/embedding model is unavailable. Embeddings are currently computed at query time rather than stored in a vector database.

## 7. Processing lifecycle

```mermaid
stateDiagram-v2
    [*] --> uploaded
    uploaded --> processing
    failed --> processing: retry
    processing --> processed: extraction completed
    processing --> failed: processing exception
    processed --> [*]
```

Invoice validation is separate from document processing status: a document may be `processed` while its invoice validation is `passed`, `review_required` or `failed`.

## 8. Background work

The prototype uses FastAPI `BackgroundTasks` for OCR/extraction. This does not provide durable scheduling across process restarts or distributed worker scaling. Production deployment should replace it with a persistent queue and worker service.

## 9. Security boundaries and limitations

- Uploaded files are assigned server-generated storage names; original path components are stripped.
- Uploads are limited to 20 MB each and accepted extensions are allowlisted.
- `.env`, database files and uploaded files are excluded from Git.
- Authentication, authorization, malware scanning, encrypted storage, durable queueing, rate limiting and production observability remain future work.
- The labeled evaluation set is small and does not demonstrate large-scale throughput or generalization to arbitrary invoice layouts.
