
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session, joinedload

from backend.database import get_db
from backend.models import Document, ProcessingEvent


router = APIRouter()

# Project directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Upload storage directory
UPLOAD_DIR = BASE_DIR / "storage" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# Supported file extensions
ALLOWED_EXTENSIONS = {
    ".pdf",
    ".jpg",
    ".jpeg",
    ".png",
    ".tif",
    ".tiff",
    ".xlsx",
    ".xls",
    ".csv",
}

# Maximum file size: 20 MB
MAX_FILE_SIZE = 20 * 1024 * 1024


def serialize_document(document):
    """
    Convert a Document and its related Invoice into API response data.
    Document status and invoice validation status remain separate.
    """

    invoice = document.invoice

    return {
        "document_id": document.document_id,
        "filename": document.filename,
        "file_type": document.file_type,
        "file_size_bytes": document.file_size,
        "status": document.status,
        "processing_error": document.processing_error,
        "uploaded_at": document.uploaded_at.isoformat(),

        # Invoice validation information
        "validation_status": (
            invoice.validation_status if invoice else "pending"
        ),
        "validation_errors": (
            invoice.validation_errors or [] if invoice else []
        ),
        "validation_warnings": (
            invoice.validation_warnings or [] if invoice else []
        ),

        # Duplicate detection information
        "is_duplicate": (
            invoice.is_duplicate if invoice else False
        ),
        "duplicate_of": (
            invoice.duplicate_of if invoice else None
        ),

        # Extracted invoice information
        "invoice_number": (
            invoice.invoice_number if invoice else None
        ),
        "supplier": (
            invoice.supplier if invoice else None
        ),
        "total": (
            float(invoice.total) if invoice and invoice.total is not None else None
        ),
        "currency": (
            invoice.currency if invoice else None
        ),
    }


@router.post("/documents/upload")
async def upload_documents(
    files: list[UploadFile] = File(...),
    db: Session = Depends(get_db)
):
    uploaded_documents = []

    for file in files:

        original_filename = file.filename or "unknown"

        # Sanitize filename
        safe_filename = original_filename.replace("\\", "/").split("/")[-1]

        if not safe_filename or safe_filename in {".", ".."}:
            raise HTTPException(
                status_code=400,
                detail="Invalid filename."
            )

        file_extension = Path(safe_filename).suffix.lower()

        # Validate extension
        if file_extension not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file format: {file_extension}"
            )

        # Generate unique identifiers
        document_id = f"doc_{uuid.uuid4().hex}"
        storage_filename = f"{document_id}{file_extension}"
        file_path = UPLOAD_DIR / storage_filename

        total_size = 0

        try:
            # Save file in chunks
            with file_path.open("wb") as destination:

                while True:
                    chunk = await file.read(1024 * 1024)

                    if not chunk:
                        break

                    total_size += len(chunk)

                    if total_size > MAX_FILE_SIZE:
                        raise HTTPException(
                            status_code=413,
                            detail=f"{safe_filename} exceeds the 20 MB limit."
                        )

                    destination.write(chunk)

            if total_size == 0:
                raise HTTPException(status_code=400, detail=f"{safe_filename} is empty.")

            # Create database record
            document = Document(
                document_id=document_id,
                filename=safe_filename,
                stored_filename=storage_filename,
                file_type=file_extension.lstrip("."),
                file_size=total_size,
                status="uploaded"
            )

            db.add(document)
            db.flush()
            db.add(ProcessingEvent(
                document_id=document_id, event_type="uploaded",
                message=f"Uploaded {safe_filename} ({total_size} bytes)."
            ))
            db.commit()
            db.refresh(document)

            uploaded_documents.append({
                "document_id": document.document_id,
                "filename": document.filename,
                "stored_filename": document.stored_filename,
                "file_type": document.file_type,
                "file_size_bytes": document.file_size,
                "status": document.status,
                "uploaded_at": document.uploaded_at.isoformat()
            })

        except Exception as error:

            # Roll back failed database transactions
            db.rollback()

            # Remove file if its database record was not saved
            if file_path.exists():
                file_path.unlink()

            if isinstance(error, HTTPException):
                raise error

            raise HTTPException(
                status_code=500,
                detail="Document upload or database storage failed."
            ) from error

        finally:
            await file.close()

    return {
        "message": "Documents uploaded and recorded successfully",
        "total_uploaded": len(uploaded_documents),
        "documents": uploaded_documents
    }


@router.get("/documents")
def list_documents(db: Session = Depends(get_db)):

    documents = (
        db.query(Document)
        .options(joinedload(Document.invoice))
        .order_by(Document.uploaded_at.desc())
        .all()
    )

    serialized_documents = [
        serialize_document(document)
        for document in documents
    ]

    # Lifecycle statistics
    processing_stats = {
        "total": len(documents),
        "uploaded": sum(
            1 for doc in documents if doc.status == "uploaded"
        ),
        "processing": sum(
            1 for doc in documents if doc.status == "processing"
        ),
        "processed": sum(
            1 for doc in documents if doc.status == "processed"
        ),
        "processing_failed": sum(
            1 for doc in documents if doc.status == "failed"
        ),
    }

    # Invoice validation statistics
    validation_stats = {
        "passed": sum(
            1 for doc in documents
            if doc.invoice and doc.invoice.validation_status == "passed"
        ),
        "review_required": sum(
            1 for doc in documents
            if doc.invoice and doc.invoice.validation_status == "review_required"
        ),
        "failed": sum(
            1 for doc in documents
            if doc.invoice and doc.invoice.validation_status == "failed"
        ),
        "pending": sum(
            1 for doc in documents
            if not doc.invoice
        ),
        "duplicates": sum(
            1 for doc in documents
            if doc.invoice and doc.invoice.is_duplicate
        ),
    }

    return {
        "total_documents": len(documents),
        "processing_stats": processing_stats,
        "validation_stats": validation_stats,
        "documents": serialized_documents
    }


@router.get("/documents/{document_id}")
def get_document(
    document_id: str,
    db: Session = Depends(get_db)
):

    document = (
        db.query(Document)
        .options(joinedload(Document.invoice))
        .filter(Document.document_id == document_id)
        .first()
    )

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    result = serialize_document(document)

    result["stored_filename"] = document.stored_filename

    return result
