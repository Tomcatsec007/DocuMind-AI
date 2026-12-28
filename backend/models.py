
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    Text,
    JSON,
    Numeric,
    String
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.database import Base


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    document_id: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        index=True,
        nullable=False
    )

    filename: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    stored_filename: Mapped[str] = mapped_column(
        String(255),
        nullable=False
    )

    file_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )

    file_size: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="uploaded",
        nullable=False
    )

    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    # Relationship with extracted invoice information
    extracted_text: Mapped[str | None] = mapped_column(Text, nullable=True)

    processing_error: Mapped[str | None] = mapped_column(Text, nullable=True)

    invoice: Mapped["Invoice | None"] = relationship(
        back_populates="document",
        uselist=False
    )


class Invoice(Base):
    __tablename__ = "invoices"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    # Link invoice information to its uploaded document
    document_id: Mapped[str] = mapped_column(
        String(100),
        ForeignKey("documents.document_id"),
        unique=True,
        nullable=False,
        index=True
    )

    invoice_number: Mapped[str | None] = mapped_column(
        String(100),
        index=True,
        nullable=True
    )

    invoice_date: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True
    )

    supplier: Mapped[str | None] = mapped_column(
        String(255),
        index=True,
        nullable=True
    )

    customer: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True
    )

    subtotal: Mapped[float | None] = mapped_column(
        Numeric(14, 2),
        nullable=True
    )

    tax: Mapped[float | None] = mapped_column(
        Numeric(14, 2),
        nullable=True
    )

    total: Mapped[float | None] = mapped_column(
        Numeric(14, 2),
        nullable=True
    )

    currency: Mapped[str | None] = mapped_column(
        String(10),
        nullable=True
    )

    # Store extracted line items as JSON
    line_items: Mapped[list | None] = mapped_column(
        JSON,
        nullable=True
    )

    # Store financial validation results
    validation_status: Mapped[str] = mapped_column(
        String(30),
        default="pending",
        nullable=False
    )

    validation_errors: Mapped[list | None] = mapped_column(
        JSON,
        nullable=True
    )

    validation_warnings: Mapped[list | None] = mapped_column(
        JSON,
        nullable=True
    )

    # Duplicate detection information
    is_duplicate: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False
    )

    duplicate_of: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True
    )

    extraction_method: Mapped[str] = mapped_column(String(40), default="rules", nullable=False)

    extracted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    # Relationship with the original document
    document: Mapped["Document"] = relationship(
        back_populates="invoice"
    )


class ProcessingEvent(Base):
    __tablename__ = "processing_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    document_id: Mapped[str] = mapped_column(String(100), ForeignKey("documents.document_id"), index=True, nullable=False)
    event_type: Mapped[str] = mapped_column(String(50), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    details: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
