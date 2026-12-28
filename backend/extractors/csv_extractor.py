"""CSV invoice parser supporting one invoice with multiple line-item rows."""
from pathlib import Path
import pandas as pd


def clean_value(value):
    if pd.isna(value):
        return None
    if isinstance(value, str):
        value = value.strip()
        return value or None
    if hasattr(value, "isoformat"):
        return value.isoformat()
    return value


def clean_number(value):
    value = clean_value(value)
    if value is None:
        return None
    try:
        return float(str(value).replace(",", ""))
    except (ValueError, TypeError):
        return None


def extract_csv(file_path: str) -> dict:
    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"File not found: {file_path}")
    try:
        frame = pd.read_csv(path, encoding="utf-8-sig")
    except pd.errors.EmptyDataError as exc:
        raise ValueError("CSV file is empty or contains no columns.") from exc
    except pd.errors.ParserError as exc:
        raise ValueError(f"Unable to parse CSV file: {exc}") from exc
    except UnicodeDecodeError:
        try:
            frame = pd.read_csv(path, encoding="latin-1")
        except Exception as exc:
            raise ValueError(f"Unable to decode CSV file: {exc}") from exc
    if frame.empty:
        raise ValueError("CSV file contains no invoice records.")
    frame.columns = frame.columns.astype(str).str.strip().str.lower()
    if frame.columns.duplicated().any():
        raise ValueError("CSV contains duplicate column names.")

    def get(row, name):
        return clean_value(row.get(name)) if name in frame.columns else None

    # A single document may contain multiple line rows, but not multiple invoices.
    invoice_numbers = {str(clean_value(v)) for v in frame.get("invoice_number", pd.Series(dtype=object)).dropna() if str(clean_value(v)).strip()}
    if len(invoice_numbers) > 1:
        raise ValueError("CSV contains multiple invoice numbers. Upload each invoice as a separate document.")

    first = frame.iloc[0]
    header_fields = ["invoice_number", "invoice_date", "supplier", "customer", "subtotal", "tax", "total", "currency"]
    invoice = {key: get(first, key) for key in header_fields}
    for key in header_fields:
        if invoice[key] is None and key in frame.columns:
            for value in frame[key].tolist()[1:]:
                value = clean_value(value)
                if value is not None:
                    invoice[key] = value
                    break
    for key in ("subtotal", "tax", "total"):
        invoice[key] = clean_number(invoice[key])

    line_items = []
    if "description" in frame.columns or "quantity" in frame.columns or "unit_price" in frame.columns:
        for _, row in frame.iterrows():
            description = get(row, "description")
            quantity = clean_number(get(row, "quantity"))
            unit_price = clean_number(get(row, "unit_price"))
            if any(value is not None for value in (description, quantity, unit_price)):
                line_items.append({"description": description, "quantity": quantity, "unit_price": unit_price})
    invoice["line_items"] = line_items
    return invoice
