# DocuMind AI — System Architecture

## 1. Overview
DocuMind AI consists of a React frontend, FastAPI backend, format-specific extraction modules, validation components, and SQLite persistence. The frontend calls backend HTTP APIs. The backend stores uploaded files, extracts invoice data, validates the data, checks for potential duplicates, and persists results.

## 2. High-level architecture

```mermaid
flowchart TD
    U[User] --> FE[React and Vite Frontend]
    FE --> API[FastAPI Application]
    API --> UP[Upload and Document Management]
    UP --> FS[(Uploaded Files)]
    UP --> PROC[Document Processing]
    PROC --> ROUTER[Format-specific Extraction]
    ROUTER --> CSV[CSV Extractor]
    ROUTER --> XLS[Excel Extractor]
    ROUTER --> PDF[Digital PDF Parser]
    ROUTER --> OCR[OCR Extractor]
    CSV --> DATA[Structured Invoice Data]
    XLS --> DATA
    PDF --> DATA
    OCR --> DATA
    DATA --> VAL[Financial Validator]
    DATA --> DUP[Duplicate Validator]
    VAL --> DB[(SQLite Database)]
    DUP --> DB
    PROC --> DB
    FE --> API
```

## 3. Components

### Frontend
The React application provides dashboard, upload, processing status, invoice result, validation findings, manual correction, search, and Review & Verify workflows. Vite supports development and production builds.

### FastAPI backend
The backend coordinates document upload, processing, retrieval, search, correction, retry where eligible, and review operations. The live OpenAPI specification is available at `/docs`.

### Upload and storage
Uploaded documents are stored under `storage/uploads/`. Document metadata and processing state are persisted in SQLite.

### Extraction
- CSV extractor: reads structured invoice information from CSV.
- Excel extractor: reads spreadsheet invoice information.
- Digital PDF parser: extracts text and applies invoice parsing rules.
- OCR extractor: processes images and scanned PDFs.
- PDF invoice parser: applies invoice-oriented parsing to extracted PDF text.

The current pipeline uses deterministic parsing and OCR; it does not use an LLM for invoice extraction.

### Validation
The financial validator checks available required information and arithmetic relationships. The duplicate validator compares normalized invoice identity fields, including invoice number and supplier, and flags potential matches for human review.

### Persistence
SQLite and SQLAlchemy models persist document, invoice, validation, and review information.

## 4. Processing lifecycle

```mermaid
flowchart TD
    A[Document uploaded] --> B[Store file and metadata]
    B --> C[Set processing status]
    C --> D[Select extractor]
    D --> E[Extract invoice fields]
    E --> F[Financial validation]
    E --> G[Duplicate check]
    F --> H[Persist invoice and findings]
    G --> H
    H --> I[Mark document processed]
    I --> J[Show result]
    J --> K{Correction required?}
    K -- Yes --> L[Save corrected fields]
    L --> M[Revalidate]
    M --> H
    K -- No --> N[Finish]
```

A document can be successfully processed while its invoice still requires review or has validation errors. Document-processing status and invoice-validation status are distinct.

## 5. Data model concepts
Exact columns and relationships are defined in `backend/models.py`.

- **Document:** uploaded source file, metadata, storage location, timestamps, and processing status.
- **Invoice:** extracted invoice identity, parties, dates, monetary values, currency, validation findings, and duplicate information supported by the implementation.
- **Invoice review:** saved human decision for a potential duplicate, including decision, reviewer, notes, and review timestamp.

The current review implementation maintains one saved review record per document and updates it when another decision is submitted. It is not an append-only event log.

## 6. API responsibilities
The backend provides operations for uploading documents, listing documents and summaries, retrieving invoice results, searching, correcting and revalidating invoices, retrying eligible failed processing, saving duplicate-review decisions, and retrieving review decisions.

Known review routes:

| Method | Route | Purpose |
|---|---|---|
| POST | `/invoices/{document_id}/review` | Save duplicate-review decision |
| GET | `/invoice-reviews` | Retrieve saved review decisions |

Use the running Swagger UI at `/docs` for the authoritative complete route list and schemas.

## 7. Error and review handling
Processing failures are separate from invoice validation failures. Potential duplicates are surfaced for human decisions rather than automatically treated as fraud. Manual corrections trigger revalidation.

## 8. Limitations
- Parser- and OCR-based extraction may not generalize to every invoice layout.
- OCR quality depends on source quality.
- Search should only be described according to the implemented database matching logic; do not claim vector semantic search without a verified implementation.
- Duplicate detection is heuristic and may produce false positives or miss differently formatted records.
- SQLite/local file storage is suitable for an assessment prototype but needs operational changes for multi-user production workloads.
- Authentication, access control, immutable audit logging, deployment hardening, and monitoring require further work.
