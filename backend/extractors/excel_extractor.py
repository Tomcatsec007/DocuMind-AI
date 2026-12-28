
from pathlib import Path

import pandas as pd


def extract_excel(file_path: str) -> dict:
    """
    Extract invoice information from an Excel file.
    Currently supports one invoice record per worksheet.
    """

    path = Path(file_path)

    # Check whether the file exists
    if not path.exists():
        raise FileNotFoundError(
            f"File not found: {file_path}"
        )

    # Read the first worksheet
    dataframe = pd.read_excel(
        path,
        sheet_name=0,
        engine="openpyxl"
    )

    # Check whether the worksheet contains data
    if dataframe.empty:
        raise ValueError(
            "Excel worksheet contains no invoice records."
        )

    # Normalize column names
    dataframe.columns = (
        dataframe.columns
        .astype(str)
        .str.strip()
        .str.lower()
    )

    # Currently support one invoice record
    if len(dataframe) != 1:
        raise ValueError(
            "Expected exactly one invoice record "
            "in the Excel worksheet."
        )

    row = dataframe.iloc[0]

    # Extract invoice information
    invoice = {
        "invoice_number": row.get("invoice_number"),
        "invoice_date": row.get("invoice_date"),
        "supplier": row.get("supplier"),
        "customer": row.get("customer"),
        "subtotal": float(row["subtotal"]),
        "tax": float(row["tax"]),
        "total": float(row["total"]),
        "currency": row.get("currency"),
        "line_items": [
            {
                "description": row.get("description"),
                "quantity": int(row["quantity"]),
                "unit_price": float(row["unit_price"])
            }
        ]
    }

    return invoice
