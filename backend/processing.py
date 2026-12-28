
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import or_
from sqlalchemy.orm import Session

from backend.database import get_db, SessionLocal
from backend.models import Document, Invoice, ProcessingEvent

from backend.extractors.csv_extractor import extract_csv
from backend.ai.extraction import extract_invoice as extract_invoice_ai
from backend.ai.local_ollama import embed_text
from backend.extractors.excel_extractor import extract_excel
from backend.extractors.pdf_extractor import extract_pdf
from backend.extractors.pdf_invoice_parser import parse_pdf_invoice
from backend.extractors.ocr_extractor import (
    extract_image_text,
    extract_scanned_pdf_text
)
from sqlalchemy import or_, text
from datetime import datetime, timezone
from backend.validators.financial_validator import validate_invoice
from backend.validators.duplicate_validator import check_duplicate_invoice


# ==========================================
# 1. API CONFIGURATION
# ==========================================

router = APIRouter(tags=["Document Processing"])

BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_DIR = BASE_DIR / "storage" / "uploads"


# ==========================================
# 2. INVOICE CORRECTION MODEL
# ==========================================

class InvoiceCorrection(BaseModel):
    invoice_number: Optional[str] = None
    invoice_date: Optional[str] = None
    supplier: Optional[str] = None
    customer: Optional[str] = None

    subtotal: Optional[float] = Field(default=None, ge=0)
    tax: Optional[float] = Field(default=None, ge=0)
    total: Optional[float] = Field(default=None, ge=0)

    currency: Optional[str] = None
    line_items: Optional[list[dict]] = None


# ==========================================
# 3. SHARED DOCUMENT PROCESSING LOGIC
# ==========================================

def process_document_logic(
    document_id: str,
    db: Session
):
    """
    Extract, validate and store an invoice.

    This function is shared by synchronous and
    background processing endpoints.
    """

    document = db.query(Document).filter(
        Document.document_id == document_id
    ).first()

    if document is None:
        raise ValueError("Document not found.")

    existing_invoice = db.query(Invoice).filter(
        Invoice.document_id == document_id
    ).first()

    if existing_invoice:
        raise ValueError("This document has already been processed.")

    file_type = document.file_type.lower().lstrip(".")

    supported_types = [
        "csv", "xlsx", "xls", "pdf",
        "jpg", "jpeg", "png", "tif", "tiff"
    ]

    if file_type not in supported_types:
        raise ValueError("Unsupported document format.")

    file_path = UPLOAD_DIR / document.stored_filename

    if not file_path.exists():
        raise ValueError("Uploaded file could not be found.")

    # --------------------------------------
    # Extract invoice information
    # --------------------------------------

    extracted_text = ""
    extraction_method = "structured_parser"
    extraction_warning = None

    if file_type == "csv":
        invoice_data = extract_csv(str(file_path))
        extracted_text = file_path.read_text(encoding="utf-8-sig", errors="replace")
    elif file_type in {"xlsx", "xls"}:
        invoice_data = extract_excel(str(file_path))
        extraction_warning = invoice_data.pop("_source_metadata", None)
        extracted_text = str(invoice_data)
    elif file_type == "pdf":
        # Page-by-page extraction keeps digital text and OCRs scanned pages in
        # the same mixed PDF instead of failing the entire document.
        pdf_result = extract_scanned_pdf_text(str(file_path))
        extracted_text = pdf_result["full_text"]
        invoice_data, extraction_method, extraction_warning = extract_invoice_ai(extracted_text)
    else:
        image_result = extract_image_text(str(file_path))
        extracted_text = image_result["full_text"]
        invoice_data, extraction_method, extraction_warning = extract_invoice_ai(extracted_text)

    document.extracted_text = extracted_text
    document.processing_error = None
    db.add(ProcessingEvent(
        document_id=document_id, event_type="extraction_completed",
        message=f"Extraction completed using {extraction_method}.",
        details={"file_type": file_type, "text_characters": len(extracted_text), "fallback_warning": extraction_warning}
    ))

    # --------------------------------------
    # Financial validation
    # --------------------------------------

    validation_result = validate_invoice(invoice_data)

    # --------------------------------------
    # Duplicate detection
    # --------------------------------------

    existing_invoices = db.query(Invoice).filter(
    Invoice.document_id != document_id
    ).all()

    previous_invoice_data = [
        {
            "document_id": item.document_id,
            "invoice_number": item.invoice_number,
            "supplier": item.supplier
        }
        for item in existing_invoices
    ]

    duplicate_result = check_duplicate_invoice(
        invoice_data,
        previous_invoice_data
    )

    if validation_result["errors"]:
        final_status = "failed"

    elif (
        validation_result["warnings"]
        or duplicate_result["is_duplicate"]
    ):
        final_status = "review_required"

    else:
        final_status = "passed"

    # --------------------------------------
    # Store invoice in database
    # --------------------------------------

    new_invoice = Invoice(
        document_id=document.document_id,
        invoice_number=invoice_data.get("invoice_number"),
        invoice_date=invoice_data.get("invoice_date"),
        supplier=invoice_data.get("supplier"),
        customer=invoice_data.get("customer"),
        subtotal=invoice_data.get("subtotal"),
        tax=invoice_data.get("tax"),
        total=invoice_data.get("total"),
        currency=invoice_data.get("currency"),
        line_items=invoice_data.get("line_items"),
        extraction_method=extraction_method,

        validation_status=final_status,
        validation_errors=validation_result["errors"],
        validation_warnings=validation_result["warnings"],

        is_duplicate=duplicate_result["is_duplicate"],
        duplicate_of=duplicate_result["duplicate_of"]
    )

    db.add(new_invoice)
    document.status = "processed"
    document.processing_error = None
    db.add(ProcessingEvent(
        document_id=document_id, event_type="validation_completed",
        message=f"Validation completed with status {final_status}.",
        details={"errors": validation_result["errors"], "warnings": validation_result["warnings"], "duplicate": duplicate_result["is_duplicate"]}
    ))

    db.commit()
    db.refresh(new_invoice)

    return {
        "message": "Document processed successfully.",
        "document_id": document.document_id,
        "filename": document.filename,
        "processing_status": document.status,

        "invoice": {
            "invoice_number": new_invoice.invoice_number,
            "invoice_date": new_invoice.invoice_date,
            "supplier": new_invoice.supplier,
            "customer": new_invoice.customer,

            "subtotal": (
                float(new_invoice.subtotal)
                if new_invoice.subtotal is not None
                else None
            ),

            "tax": (
                float(new_invoice.tax)
                if new_invoice.tax is not None
                else None
            ),

            "total": (
                float(new_invoice.total)
                if new_invoice.total is not None
                else None
            ),

            "currency": new_invoice.currency,
            "line_items": new_invoice.line_items
        },

        "validation": {
            "status": new_invoice.validation_status,
            "errors": new_invoice.validation_errors,
            "warnings": new_invoice.validation_warnings
        },

        "duplicate_check": duplicate_result
    }


# ==========================================
# 4. BACKGROUND TASK
# ==========================================

def process_document_background(document_id: str):
    """
    Process a document in the background.

    A new database session is created for this task.
    """

    db = SessionLocal()

    try:

        document = db.query(Document).filter(
            Document.document_id == document_id
        ).first()

        if document is None:
            return

        # Do not process an already completed document
        existing_invoice = db.query(Invoice).filter(
            Invoice.document_id == document_id
        ).first()

        if existing_invoice:
            return

        process_document_logic(document_id, db)

    except Exception as error:

        db.rollback()

        document = db.query(Document).filter(
            Document.document_id == document_id
        ).first()

        if document is not None:
            document.status = "failed"
            document.processing_error = str(error)[:2000]
            db.add(ProcessingEvent(document_id=document_id, event_type="processing_failed", message=str(error)[:2000]))
            db.commit()

        print(
            f"Background processing failed for "
            f"{document_id}: {error}"
        )

    finally:
        db.close()


# ==========================================
# 5. SYNCHRONOUS PROCESSING API
# ==========================================

@router.post("/documents/{document_id}/process")
def process_document(
    document_id: str,
    db: Session = Depends(get_db)
):

    document = db.query(Document).filter(
        Document.document_id == document_id
    ).first()

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    existing_invoice = db.query(Invoice).filter(
        Invoice.document_id == document_id
    ).first()

    if existing_invoice:
        raise HTTPException(
            status_code=409,
            detail="This document has already been processed."
        )

    if document.status == "processing":
        raise HTTPException(
            status_code=409,
            detail="This document is already being processed."
        )

    try:
        document.status = "processing"
        document.processing_error = None
        db.add(ProcessingEvent(document_id=document_id, event_type="processing_started", message="Synchronous processing started."))
        db.commit()

        return process_document_logic(document_id, db)

    except Exception as error:

        db.rollback()

        document = db.query(Document).filter(
            Document.document_id == document_id
        ).first()

        if document is not None:
            document.status = "failed"
            document.processing_error = str(error)[:2000]
            db.add(ProcessingEvent(document_id=document_id, event_type="processing_failed", message=str(error)[:2000]))
            db.commit()

        raise HTTPException(
            status_code=500,
            detail=f"Document processing failed: {str(error)}"
        )


# ==========================================
# 6. ASYNCHRONOUS PROCESSING API
# ==========================================

@router.post("/documents/{document_id}/process-async")
def process_document_async(
    document_id: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):

    document = db.query(Document).filter(
        Document.document_id == document_id
    ).first()

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    existing_invoice = db.query(Invoice).filter(
        Invoice.document_id == document_id
    ).first()

    if existing_invoice:
        raise HTTPException(
            status_code=409,
            detail="This document has already been processed."
        )

    if document.status == "processing":
        raise HTTPException(
            status_code=409,
            detail="This document is already being processed."
        )

    if document.status == "processed":
        raise HTTPException(
            status_code=409,
            detail="This document has already been processed."
        )

    file_path = UPLOAD_DIR / document.stored_filename

    if not file_path.exists():
        raise HTTPException(
            status_code=404,
            detail="Uploaded file could not be found."
        )

    # Mark document as processing before scheduling task
    document.status = "processing"
    document.processing_error = None
    db.add(ProcessingEvent(document_id=document_id, event_type="processing_started", message="Background processing scheduled."))
    db.commit()

    # Schedule background task
    background_tasks.add_task(
        process_document_background,
        document_id
    )

    return {
        "message": "Document processing started in the background.",
        "document_id": document_id,
        "filename": document.filename,
        "processing_status": "processing"
    }



# ==========================================
# 6.1. RETRY FAILED DOCUMENT PROCESSING API
# ==========================================

@router.post("/documents/{document_id}/retry")
def retry_document_processing(
    document_id: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    Retry background processing for a document whose previous
    processing attempt failed.
    """

    document = db.query(Document).filter(
        Document.document_id == document_id
    ).first()

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    # A retry is allowed only after a processing failure.
    if document.status != "failed":
        raise HTTPException(
            status_code=409,
            detail=(
                "Only documents with status 'failed' can be retried. "
                f"Current status: {document.status}"
            )
        )

    # Do not create a second invoice record for the same document.
    existing_invoice = db.query(Invoice).filter(
        Invoice.document_id == document_id
    ).first()

    if existing_invoice is not None:
        raise HTTPException(
            status_code=409,
            detail=(
                "An invoice record already exists for this document. "
                "Manual review or correction is required instead of retry."
            )
        )

    file_path = UPLOAD_DIR / document.stored_filename

    if not file_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Uploaded file could not be found."
        )

    # Mark it as processing before scheduling the background task.
    document.status = "processing"
    document.processing_error = None
    db.add(ProcessingEvent(document_id=document_id, event_type="retry_started", message="Retry processing scheduled."))

    try:
        db.commit()
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Could not update document status before retry."
        )

    background_tasks.add_task(
        process_document_background,
        document_id
    )

    return {
        "message": "Document retry started in the background.",
        "document_id": document_id,
        "filename": document.filename,
        "processing_status": "processing"
    }



# ==========================================
# 7. GET DOCUMENT PROCESSING RESULTS API
# ==========================================

@router.get("/documents/{document_id}/result")
def get_document_result(
    document_id: str,
    db: Session = Depends(get_db)
):
    document = db.query(Document).filter(
        Document.document_id == document_id
    ).first()

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    invoice = db.query(Invoice).filter(
        Invoice.document_id == document_id
    ).first()

    result = {
        "document": {
            "document_id": document.document_id,
            "filename": document.filename,
            "file_type": document.file_type,
            "file_size": document.file_size,
            "processing_status": document.status,
            "processing_error": document.processing_error,
            "uploaded_at": document.uploaded_at
        },
        "invoice": None
    }

    if invoice is not None:
        duplicate_details = {
            "is_duplicate": invoice.is_duplicate,
            "duplicate_of": invoice.duplicate_of,
            "original_invoice": None
        }

        # Retrieve the original invoice when a duplicate is detected.
        if invoice.is_duplicate and invoice.duplicate_of:
            original_invoice = db.query(Invoice).filter(
                Invoice.document_id == invoice.duplicate_of
            ).first()

            original_document = db.query(Document).filter(
                Document.document_id == invoice.duplicate_of
            ).first()

            if original_invoice is not None:
                duplicate_details["original_invoice"] = {
                    "document_id": original_invoice.document_id,
                    "filename": (
                        original_document.filename
                        if original_document else None
                    ),
                    "invoice_number": original_invoice.invoice_number,
                    "supplier": original_invoice.supplier,
                    "customer": original_invoice.customer,
                    "total": (
                        float(original_invoice.total)
                        if original_invoice.total is not None
                        else None
                    ),
                    "currency": original_invoice.currency
                }

        result["invoice"] = {
            "invoice_number": invoice.invoice_number,
            "invoice_date": invoice.invoice_date,
            "supplier": invoice.supplier,
            "customer": invoice.customer,
            "subtotal": (
                float(invoice.subtotal)
                if invoice.subtotal is not None
                else None
            ),
            "tax": (
                float(invoice.tax)
                if invoice.tax is not None
                else None
            ),
            "total": (
                float(invoice.total)
                if invoice.total is not None
                else None
            ),
            "currency": invoice.currency,
            "line_items": invoice.line_items,
            "extraction_method": invoice.extraction_method,
            "validation": {
                "status": invoice.validation_status,
                "errors": invoice.validation_errors,
                "warnings": invoice.validation_warnings
            },
            "duplicate_check": duplicate_details,
            "extracted_at": invoice.extracted_at
        }

    return result


# ==========================================
# 8. INVOICE SEARCH API
# ==========================================

@router.get("/invoices/search")
def search_invoices(
    query: str,
    limit: int = 20,
    db: Session = Depends(get_db)
):

    if not query.strip():
        raise HTTPException(
            status_code=400,
            detail="Search query cannot be empty."
        )

    if limit < 1 or limit > 100:
        raise HTTPException(
            status_code=400,
            detail="Limit must be between 1 and 100."
        )

    search_term = f"%{query.strip()}%"

    invoices = db.query(Invoice).filter(
        or_(
            Invoice.invoice_number.ilike(search_term),
            Invoice.supplier.ilike(search_term),
            Invoice.customer.ilike(search_term)
        )
    ).order_by(
        Invoice.id.desc()
    ).limit(limit).all()

    return {
        "query": query,
        "total_results": len(invoices),

        "results": [
            {
                "document_id": invoice.document_id,
                "invoice_number": invoice.invoice_number,
                "invoice_date": invoice.invoice_date,
                "supplier": invoice.supplier,
                "customer": invoice.customer,

                "total": (
                    float(invoice.total)
                    if invoice.total is not None
                    else None
                ),

                "currency": invoice.currency,
                "validation_status": invoice.validation_status,
                "is_duplicate": invoice.is_duplicate
            }
            for invoice in invoices
        ]
    }


# ==========================================
# 8.1. SEMANTIC SEARCH (LOCAL OLLAMA EMBEDDINGS)
# ==========================================

@router.get("/invoices/search/semantic")
def semantic_search_invoices(
    query: str, limit: int = 10, db: Session = Depends(get_db)
):
    """Semantic search powered by a local Ollama embedding model.

    This endpoint deliberately returns 503 when Ollama is unavailable; it
    does not silently label keyword matching as semantic search.
    """
    if not query.strip():
        raise HTTPException(status_code=400, detail="Search query cannot be empty.")
    if limit < 1 or limit > 50:
        raise HTTPException(status_code=400, detail="Limit must be between 1 and 50.")
    try:
        query_vector = embed_text(query)
        invoices = db.query(Invoice).order_by(Invoice.id.desc()).limit(500).all()
        scored = []
        import math
        for invoice in invoices:
            document = db.query(Document).filter(Document.document_id == invoice.document_id).first()
            content = (document.extracted_text if document else None) or " ".join(str(v or "") for v in [invoice.invoice_number, invoice.supplier, invoice.customer, invoice.currency, invoice.line_items])
            if not content.strip():
                continue
            vector = embed_text(content[:8000])
            if len(vector) != len(query_vector):
                continue
            dot = sum(a*b for a, b in zip(query_vector, vector))
            norm_a = math.sqrt(sum(a*a for a in query_vector))
            norm_b = math.sqrt(sum(b*b for b in vector))
            score = dot / (norm_a * norm_b) if norm_a and norm_b else 0.0
            scored.append((score, invoice))
        scored.sort(key=lambda item: item[0], reverse=True)
        return {"query": query, "search_type": "local_embedding_semantic", "model": "Ollama configured embedding model", "total_results": min(limit, len(scored)), "results": [{"document_id": inv.document_id, "invoice_number": inv.invoice_number, "supplier": inv.supplier, "customer": inv.customer, "total": float(inv.total) if inv.total is not None else None, "currency": inv.currency, "validation_status": inv.validation_status, "similarity": round(score, 4)} for score, inv in scored[:limit]]}
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Local semantic search unavailable. Start Ollama and pull the configured embedding model. Details: {exc}") from exc


@router.get("/documents/{document_id}/events")
def get_document_events(document_id: str, db: Session = Depends(get_db)):
    document = db.query(Document).filter(Document.document_id == document_id).first()
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found.")
    events = db.query(ProcessingEvent).filter(ProcessingEvent.document_id == document_id).order_by(ProcessingEvent.created_at.asc()).all()
    return {"document_id": document_id, "events": [{"event_type": e.event_type, "message": e.message, "details": e.details, "created_at": e.created_at.isoformat()} for e in events]}


# ==========================================
# 9. MANUAL INVOICE CORRECTION API
# ==========================================

@router.patch("/invoices/{document_id}/correct")
def correct_invoice(
    document_id: str,
    correction: InvoiceCorrection,
    db: Session = Depends(get_db)
):

    document = db.query(Document).filter(
        Document.document_id == document_id
    ).first()

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    invoice = db.query(Invoice).filter(
        Invoice.document_id == document_id
    ).first()

    if invoice is None:
        raise HTTPException(
            status_code=404,
            detail="Invoice has not been processed yet."
        )

    updates = correction.model_dump(exclude_unset=True)

    if not updates:
        raise HTTPException(
            status_code=400,
            detail="No correction fields were provided."
        )

    try:

        for field, value in updates.items():
            setattr(invoice, field, value)

        invoice_data = {
            "invoice_number": invoice.invoice_number,
            "invoice_date": invoice.invoice_date,
            "supplier": invoice.supplier,
            "customer": invoice.customer,

            "subtotal": (
                float(invoice.subtotal)
                if invoice.subtotal is not None
                else None
            ),

            "tax": (
                float(invoice.tax)
                if invoice.tax is not None
                else None
            ),

            "total": (
                float(invoice.total)
                if invoice.total is not None
                else None
            ),

            "currency": invoice.currency,
            "line_items": invoice.line_items
        }

        validation_result = validate_invoice(invoice_data)

        existing_invoices = db.query(Invoice).filter(
            Invoice.document_id != document_id
        ).all()

        previous_invoice_data = [
            {
                "document_id": item.document_id,
                "invoice_number": item.invoice_number,
                "supplier": item.supplier
            }
            for item in existing_invoices
        ]

        duplicate_result = check_duplicate_invoice(
            invoice_data,
            previous_invoice_data
        )

        invoice.is_duplicate = duplicate_result["is_duplicate"]
        invoice.duplicate_of = duplicate_result["duplicate_of"]

        invoice.validation_errors = validation_result["errors"]
        invoice.validation_warnings = validation_result["warnings"]

        if validation_result["errors"]:
            invoice.validation_status = "failed"

        elif (
            validation_result["warnings"]
            or duplicate_result["is_duplicate"]
        ):
            invoice.validation_status = "review_required"

        else:
            invoice.validation_status = "passed"

        db.add(ProcessingEvent(document_id=document_id, event_type="invoice_corrected", message="Invoice fields corrected and revalidated.", details={"updated_fields": list(updates.keys()), "validation_status": invoice.validation_status}))
        db.commit()
        db.refresh(invoice)

        return {
            "message": "Invoice corrected and revalidated successfully.",
            "document_id": document_id,
            "updated_fields": list(updates.keys()),

            "invoice": invoice_data,

            "validation": {
                "status": invoice.validation_status,
                "errors": invoice.validation_errors,
                "warnings": invoice.validation_warnings
            },

            "duplicate_check": {
                "is_duplicate": invoice.is_duplicate,
                "duplicate_of": invoice.duplicate_of
            }
        }

    except Exception as error:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail=f"Invoice correction failed: {str(error)}"
        )

# ==========================================
# 10. MANUAL REVIEW DECISION API
# ==========================================

class ReviewDecision(BaseModel):
    decision: str = Field(
        ...,
        pattern="^(confirmed_duplicate|not_duplicate)$"
    )
    reviewer: str = Field(
        default="Administrator",
        min_length=1,
        max_length=100
    )
    notes: Optional[str] = None


def ensure_review_table(db: Session):
    """Create the review history table if it does not exist."""

    db.execute(text("""
        CREATE TABLE IF NOT EXISTS invoice_reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            document_id VARCHAR(100) NOT NULL UNIQUE,
            decision VARCHAR(50) NOT NULL,
            reviewer VARCHAR(100) NOT NULL,
            notes TEXT,
            reviewed_at DATETIME NOT NULL
        )
    """))
    db.commit()


@router.post("/invoices/{document_id}/review")
def save_review_decision(
    document_id: str,
    review: ReviewDecision,
    db: Session = Depends(get_db)
):
    document = db.query(Document).filter(
        Document.document_id == document_id
    ).first()

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    invoice = db.query(Invoice).filter(
        Invoice.document_id == document_id
    ).first()

    if invoice is None:
        raise HTTPException(
            status_code=404,
            detail="Invoice has not been processed."
        )

    ensure_review_table(db)

    reviewed_at = datetime.now(timezone.utc).isoformat()

    try:
        db.execute(
            text("""
                INSERT INTO invoice_reviews (
                    document_id,
                    decision,
                    reviewer,
                    notes,
                    reviewed_at
                )
                VALUES (
                    :document_id,
                    :decision,
                    :reviewer,
                    :notes,
                    :reviewed_at
                )
                ON CONFLICT(document_id)
                DO UPDATE SET
                    decision = excluded.decision,
                    reviewer = excluded.reviewer,
                    notes = excluded.notes,
                    reviewed_at = excluded.reviewed_at
            """),
            {
                "document_id": document_id,
                "decision": review.decision,
                "reviewer": review.reviewer,
                "notes": review.notes,
                "reviewed_at": reviewed_at
            }
        )

        db.commit()

        return {
            "message": "Review decision saved successfully.",
            "document_id": document_id,
            "decision": review.decision,
            "reviewer": review.reviewer,
            "reviewed_at": reviewed_at
        }

    except Exception as error:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Could not save review decision: {str(error)}"
        )


@router.get("/invoice-reviews")
def get_review_decisions(
    db: Session = Depends(get_db)
):
    ensure_review_table(db)

    rows = db.execute(
        text("""
            SELECT
                document_id,
                decision,
                reviewer,
                notes,
                reviewed_at
            FROM invoice_reviews
            ORDER BY reviewed_at DESC
        """)
    ).mappings().all()

    return {
        "total_reviews": len(rows),
        "reviews": [dict(row) for row in rows]
    }
