# Database Schema

SQLite database: `storage/documind.db`. SQLAlchemy models are in `backend/models.py`. Tables are created at startup; a lightweight migration adds new document/invoice columns to an existing local database.

## `documents`

| Column | Type | Purpose |
|---|---|---|
| id | Integer PK | Internal row identifier |
| document_id | String, unique/indexed | Public document identifier |
| filename | String | Sanitized original filename |
| stored_filename | String | Server-generated storage filename |
| file_type | String | File extension/type |
| file_size | Integer | Uploaded bytes |
| status | String | uploaded / processing / processed / failed |
| uploaded_at | DateTime | Upload timestamp |
| extracted_text | Text, nullable | Persisted extracted document text |
| processing_error | Text, nullable | Most recent processing failure |

Relationship: one document has zero or one invoice.

## `invoices`

| Column | Type | Purpose |
|---|---|---|
| id | Integer PK | Internal row identifier |
| document_id | FK, unique | Parent document |
| invoice_number | String, nullable | Extracted invoice identifier |
| invoice_date | String, nullable | Invoice date |
| supplier / customer | String, nullable | Parties |
| subtotal / tax / total | Numeric(14,2), nullable | Financial values |
| currency | String, nullable | Currency code |
| line_items | JSON, nullable | Description, quantity and unit price |
| validation_status | String | passed / review_required / failed |
| validation_errors / validation_warnings | JSON | Validation findings |
| is_duplicate | Boolean | Potential duplicate flag |
| duplicate_of | String, nullable | Original document identifier |
| extraction_method | String | structured_parser / ollama_local / rules_fallback / rules |
| extracted_at | DateTime | Extraction timestamp |

## `processing_events`

| Column | Type | Purpose |
|---|---|---|
| id | Integer PK | Event identifier |
| document_id | FK | Parent document |
| event_type | String | uploaded, processing_started, extraction_completed, validation_completed, processing_failed, retry_started, invoice_corrected |
| message | Text | Human-readable event description |
| details | JSON, nullable | Event-specific metadata |
| created_at | DateTime | Event timestamp |

## `invoice_reviews`

Created by the review API. Stores document_id, decision, reviewer, notes and reviewed_at. It uses one current review decision per document and updates that row when a new decision is saved; it is not an immutable audit trail.

## Relationships

```mermaid
erDiagram
    DOCUMENTS ||--o| INVOICES : produces
    DOCUMENTS ||--o{ PROCESSING_EVENTS : records
    DOCUMENTS ||--o| INVOICE_REVIEWS : receives_current_review
    DOCUMENTS {
      int id PK
      string document_id UK
      string filename
      string status
      text extracted_text
      text processing_error
    }
    INVOICES {
      int id PK
      string document_id FK
      string invoice_number
      string supplier
      numeric subtotal
      numeric tax
      numeric total
      json line_items
      string validation_status
      string extraction_method
    }
    PROCESSING_EVENTS {
      int id PK
      string document_id FK
      string event_type
      text message
      json details
    }
```
