
from decimal import Decimal, InvalidOperation


def to_decimal(value, field_name):
    """Convert a financial value safely into Decimal."""

    try:
        return Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError(
            f"Invalid numeric value for {field_name}: {value}"
        )


def validate_invoice(invoice: dict) -> dict:
    """
    Validate invoice fields, financial calculations,
    and line items.
    """

    errors = []
    warnings = []

    # Required invoice fields
    required_fields = [
        "invoice_number",
        "invoice_date",
        "supplier",
        "customer",
        "subtotal",
        "tax",
        "total",
        "currency"
    ]

    for field in required_fields:
        value = invoice.get(field)

        if value is None or str(value).strip() == "":
            errors.append(
                f"Missing required field: {field}."
            )

    # Validate financial fields
    financial_values = {}

    for field in ["subtotal", "tax", "total"]:
        value = invoice.get(field)

        if value is None or str(value).strip() == "":
            continue

        try:
            financial_values[field] = to_decimal(
                value, field
            )
        except ValueError as error:
            errors.append(str(error))

    subtotal = financial_values.get("subtotal")
    tax = financial_values.get("tax")
    total = financial_values.get("total")

    # Rule 1: Financial values must not be negative
    for field, value in financial_values.items():
        if value < 0:
            errors.append(
                f"{field.capitalize()} cannot be negative."
            )

    # Rule 2: Subtotal + tax must equal total
    calculated_total = None

    if subtotal is not None and tax is not None:
        calculated_total = subtotal + tax

        if total is not None:
            if abs(calculated_total - total) > Decimal("0.01"):
                errors.append(
                    f"Total mismatch: expected {calculated_total}, "
                    f"but received {total}."
                )

    # Rule 3: Validate line items when available
    line_items = invoice.get("line_items")

    calculated_subtotal = None

    if not line_items:
        warnings.append(
            "Line items are missing; subtotal could not be verified."
        )

    elif subtotal is not None:
        calculated_subtotal = Decimal("0")

        for index, item in enumerate(line_items, start=1):

            try:
                quantity = to_decimal(
                    item.get("quantity"),
                    f"line item {index} quantity"
                )

                unit_price = to_decimal(
                    item.get("unit_price"),
                    f"line item {index} unit price"
                )

            except (ValueError, AttributeError) as error:
                errors.append(str(error))
                continue

            if quantity < 0 or unit_price < 0:
                errors.append(
                    f"Line item {index}: quantity and "
                    "unit price cannot be negative."
                )
                continue

            calculated_subtotal += quantity * unit_price

        if abs(calculated_subtotal - subtotal) > Decimal("0.01"):
            errors.append(
                f"Subtotal mismatch: line items calculate to "
                f"{calculated_subtotal}, but invoice subtotal is "
                f"{subtotal}."
            )

    # Determine validation status
    if errors:
        status = "failed"
    elif warnings:
        status = "review_required"
    else:
        status = "passed"

    return {
        "validation_status": status,
        "is_valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "calculated_total": (
            float(calculated_total)
            if calculated_total is not None
            else None
        ),
        "calculated_subtotal": (
            float(calculated_subtotal)
            if calculated_subtotal is not None
            else None
        )
    }
