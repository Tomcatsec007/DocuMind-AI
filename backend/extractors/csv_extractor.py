
from pathlib import Path

import pandas as pd


def clean_value(value):
    """Convert empty or NaN values into None."""

    if pd.isna(value):
        return None

    if isinstance(value, str):
        value = value.strip()

        if not value:
            return None

    return value


def clean_number(value):
    """
    Safely convert a numeric value.

    Missing or invalid values return None so that
    financial validation can identify the missing data.
    """

    value = clean_value(value)

    if value is None:
        return None

    try:
        return float(value)
    except (ValueError, TypeError):
        return None


def extract_csv(file_path: str) -> dict:
    """
    Extract invoice information from a CSV file.

    Supports one invoice record per CSV file.
    Missing fields are returned as None instead of
    causing KeyError exceptions.
    """

    path = Path(file_path)

    # Check whether the file exists.
    if not path.is_file():
        raise FileNotFoundError(
            f"File not found: {file_path}"
        )

    # Read CSV file.
    try:
        dataframe = pd.read_csv(path)
    except pd.errors.EmptyDataError:
        raise ValueError(
            "CSV file is empty or contains no columns."
        )
    except pd.errors.ParserError as error:
        raise ValueError(
            f"Unable to parse CSV file: {error}"
        )

    # Check whether the CSV contains data.
    if dataframe.empty:
        raise ValueError(
            "CSV file contains no invoice records."
        )

    # Normalize column names.
    dataframe.columns = (
        dataframe.columns
        .astype(str)
        .str.strip()
        .str.lower()
    )

    # Reject duplicate column names.
    if dataframe.columns.duplicated().any():
        raise ValueError(
            "CSV contains duplicate column names."
        )

    # Currently support one invoice per CSV file.
    if len(dataframe) != 1:
        raise ValueError(
            "Expected exactly one invoice record in the CSV file."
        )

    row = dataframe.iloc[0]

    # Safely retrieve a field.
    def get_field(field_name):
        if field_name not in dataframe.columns:
            return None

        return clean_value(row.get(field_name))

    # Extract line-item information.
    description = get_field("description")
    quantity = clean_number(get_field("quantity"))
    unit_price = clean_number(get_field("unit_price"))

    line_items = []

    if (
        description is not None
        or quantity is not None
        or unit_price is not None
    ):
        line_items.append({
            "description": description,
            "quantity": quantity,
            "unit_price": unit_price
        })

    # Build invoice information.
    invoice = {
        "invoice_number": get_field("invoice_number"),
        "invoice_date": get_field("invoice_date"),
        "supplier": get_field("supplier"),
        "customer": get_field("customer"),

        "subtotal": clean_number(get_field("subtotal")),
        "tax": clean_number(get_field("tax")),
        "total": clean_number(get_field("total")),

        "currency": get_field("currency"),
        "line_items": line_items
    }

    return invoice
