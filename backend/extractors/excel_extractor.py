"""Excel parser supporting multiple worksheets and line-item rows.

One uploaded workbook represents one invoice. Multiple worksheets and rows
are combined when they refer to the same invoice. Workbooks containing more
than one distinct invoice number are rejected to avoid silently merging them.
"""
from pathlib import Path
import pandas as pd


def _clean(value):
    if pd.isna(value): return None
    if isinstance(value, str):
        value = value.strip()
        return value or None
    if hasattr(value, "isoformat"): return value.isoformat()
    return value


def _number(value):
    value = _clean(value)
    if value is None: return None
    try: return float(str(value).replace(",", ""))
    except (TypeError, ValueError): return None


def extract_excel(file_path: str) -> dict:
    path = Path(file_path)
    if not path.is_file(): raise FileNotFoundError(f"File not found: {file_path}")
    engine = "xlrd" if path.suffix.lower() == ".xls" else "openpyxl"
    try:
        sheets = pd.read_excel(path, sheet_name=None, engine=engine)
    except ImportError as exc:
        raise ValueError("Legacy .xls support requires xlrd. Install it with: pip install xlrd") from exc
    except Exception as exc:
        raise ValueError(f"Unable to read Excel workbook: {exc}") from exc
    if not sheets: raise ValueError("Excel workbook contains no worksheets.")

    frames = []
    for name, frame in sheets.items():
        if frame is None or frame.empty: continue
        frame = frame.copy()
        frame.columns = frame.columns.astype(str).str.strip().str.lower()
        frame = frame.dropna(how="all")
        if not frame.empty:
            frame["__sheet_name"] = name
            frames.append(frame)
    if not frames: raise ValueError("Excel workbook contains no non-empty worksheet data.")

    all_columns = set().union(*(set(frame.columns) for frame in frames))
    if not ({"invoice_number", "supplier", "subtotal"} & all_columns):
        raise ValueError("No recognizable invoice columns were found in the workbook.")
    combined = pd.concat(frames, ignore_index=True, sort=False)
    invoice_numbers = {str(_clean(v)) for v in combined.get("invoice_number", pd.Series(dtype=object)).dropna() if str(_clean(v)).strip()}
    if len(invoice_numbers) > 1:
        raise ValueError("Workbook contains multiple invoice numbers. Upload each invoice as a separate document.")

    result = {}
    for key in ["invoice_number", "invoice_date", "supplier", "customer", "subtotal", "tax", "total", "currency"]:
        result[key] = None
        if key in combined.columns:
            for value in combined[key].tolist():
                value = _clean(value)
                if value is not None:
                    result[key] = value
                    break
    for key in ("subtotal", "tax", "total"):
        result[key] = _number(result[key])

    items = []
    for _, row in combined.iterrows():
        description = _clean(row.get("description"))
        quantity = _number(row.get("quantity"))
        unit_price = _number(row.get("unit_price"))
        if any(value is not None for value in (description, quantity, unit_price)):
            items.append({"description": description, "quantity": quantity, "unit_price": unit_price})
    result["line_items"] = items
    result["_source_metadata"] = {"worksheets": list(sheets.keys()), "non_empty_worksheets": [f["__sheet_name"].iloc[0] for f in frames]}
    return result
