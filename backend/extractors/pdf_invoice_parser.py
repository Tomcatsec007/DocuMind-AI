
import re


def extract_field(pattern: str, text: str):
    """Extract a single field using a regular expression."""

    match = re.search(
        pattern,
        text,
        flags=re.IGNORECASE | re.MULTILINE
    )

    if match:
        return match.group(1).strip()

    return None


def extract_number(pattern: str, text):
    """Extract a numeric value safely."""

    value = extract_field(pattern, text)

    if value is None:
        return None

    try:
        return float(value.replace(",", ""))
    except ValueError:
        return None


def parse_pdf_invoice(pdf_text: str) -> dict:
    """
    Convert extracted PDF text into structured invoice data.

    Supports the labelled invoice format used in our test.
    Missing fields remain None instead of being invented.
    """

    if not pdf_text or not pdf_text.strip():
        raise ValueError("PDF text is empty.")

    # Extract invoice information
    invoice_number = extract_field(
        r"Invoice Number:\s*(.+)",
        pdf_text
    )

    invoice_date = extract_field(
        r"Invoice Date:\s*(.+)",
        pdf_text
    )

    supplier = extract_field(
        r"Supplier:\s*(.+)",
        pdf_text
    )

    customer = extract_field(
        r"Customer:\s*(.+)",
        pdf_text
    )

    description = extract_field(
        r"Description:\s*(.+)",
        pdf_text
    )

    quantity = extract_number(
        r"Quantity:\s*([\d,]+(?:\.\d+)?)",
        pdf_text
    )

    unit_price = extract_number(
        r"Unit Price:\s*([\d,]+(?:\.\d+)?)",
        pdf_text
    )

    subtotal = extract_number(
        r"Subtotal:\s*([\d,]+(?:\.\d+)?)",
        pdf_text
    )

    tax = extract_number(
        r"Tax:\s*([\d,]+(?:\.\d+)?)",
        pdf_text
    )

    total = extract_number(r"^\s*Total:\s*([\d,]+(?:\.\d+)?)", pdf_text)

    currency = extract_field(
        r"Currency:\s*([A-Za-z]{3})",
        pdf_text
    )

    # Build line items only when their fields are available
    line_items = []

    if (
        description is not None
        and quantity is not None
        and unit_price is not None
    ):
        line_items.append({
            "description": description,
            "quantity": quantity,
            "unit_price": unit_price
        })

    return {
        "invoice_number": invoice_number,
        "invoice_date": invoice_date,
        "supplier": supplier,
        "customer": customer,
        "subtotal": subtotal,
        "tax": tax,
        "total": total,
        "currency": currency,
        "line_items": line_items
    }
