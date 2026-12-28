
import re


def normalize_value(value: str) -> str:
    """Normalize text for consistent invoice comparison."""

    if value is None:
        return ""

    text = str(value).strip().lower()
    text = re.sub(r"[.,]", "", text)
    text = " ".join(text.split())

    return text


def normalize_supplier(value: str) -> str:
    """Normalize common legal company suffixes."""

    text = normalize_value(value)

    suffixes = (
        " limited",
        " ltd",
        " incorporated",
        " inc",
        " corporation",
        " corp",
        " company",
        " co",
    )

    changed = True
    while changed:
        changed = False
        for suffix in suffixes:
            if text.endswith(suffix):
                text = text[:-len(suffix)].strip()
                changed = True
                break

    return text


def check_duplicate_invoice(
    invoice: dict,
    existing_invoices: list[dict]
) -> dict:
    """
    A potential duplicate requires matching invoice number
    and normalized supplier name.
    """

    invoice_number = normalize_value(
        invoice.get("invoice_number")
    )

    supplier = normalize_supplier(
        invoice.get("supplier")
    )

    if not invoice_number or not supplier:
        return {
            "is_duplicate": False,
            "message": (
                "Cannot check duplicates: invoice number "
                "or supplier is missing."
            ),
            "duplicate_of": None
        }

    for existing in existing_invoices:

        existing_number = normalize_value(
            existing.get("invoice_number")
        )

        existing_supplier = normalize_supplier(
            existing.get("supplier")
        )

        if (
            invoice_number == existing_number
            and supplier == existing_supplier
        ):
            return {
                "is_duplicate": True,
                "message": (
                    "Potential duplicate found for "
                    f"{invoice.get('supplier')} "
                    f"(Invoice: {invoice.get('invoice_number')})."
                ),
                "duplicate_of": existing.get("document_id")
            }

    return {
        "is_duplicate": False,
        "message": "No duplicate invoice found.",
        "duplicate_of": None
    }
