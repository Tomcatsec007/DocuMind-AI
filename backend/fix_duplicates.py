
from backend.database import SessionLocal
from backend.models import Invoice
from backend.validators.duplicate_validator import (
    normalize_value,
    normalize_supplier
)


def recalculate_duplicates():
    db = SessionLocal()

    try:
        invoices = (
            db.query(Invoice)
            .order_by(Invoice.extracted_at.asc(), Invoice.id.asc())
            .all()
        )

        seen = {}
        updated_count = 0
        duplicate_count = 0

        for invoice in invoices:

            invoice_number = normalize_value(
                invoice.invoice_number
            )

            supplier = normalize_supplier(
                invoice.supplier
            )

            # Missing identification fields cannot be
            # reliably classified as duplicates.
            if not invoice_number or not supplier:
                new_duplicate = False
                new_duplicate_of = None

            else:
                key = (invoice_number, supplier)

                if key in seen:
                    new_duplicate = True
                    new_duplicate_of = seen[key]
                    duplicate_count += 1

                else:
                    new_duplicate = False
                    new_duplicate_of = None
                    seen[key] = invoice.document_id

            if (
                invoice.is_duplicate != new_duplicate
                or invoice.duplicate_of != new_duplicate_of
            ):
                updated_count += 1

            invoice.is_duplicate = new_duplicate
            invoice.duplicate_of = new_duplicate_of

            # Preserve financial validation failures.
            # Otherwise, duplicates require manual review.
            if invoice.validation_status != "failed":
                if new_duplicate:
                    invoice.validation_status = "review_required"

                elif invoice.validation_status == "review_required":
                    warnings = invoice.validation_warnings or []

                    if not warnings:
                        invoice.validation_status = "passed"

        db.commit()

        print("Duplicate recalculation completed.")
        print(f"Total invoices: {len(invoices)}")
        print(f"Duplicate invoices: {duplicate_count}")
        print(f"Records updated: {updated_count}")

        print("\nInvoice duplicate summary:")

        for invoice in invoices:
            print(
                f"{invoice.invoice_number} | "
                f"{invoice.supplier} | "
                f"Duplicate: {invoice.is_duplicate} | "
                f"Duplicate of: {invoice.duplicate_of}"
            )

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    recalculate_duplicates()
