
from backend.extractors.csv_extractor import extract_csv
from backend.validators.financial_validator import validate_invoice


sample_files = [
    "test_samples/invoice_1001.csv",
    "test_samples/invoice_1002.csv",
    "test_samples/invoice_1003.csv"
]

for file_path in sample_files:

    print("\n" + "=" * 50)
    print("Validating:", file_path)

    invoice = extract_csv(file_path)

    result = validate_invoice(invoice)

    print("Invoice:", invoice["invoice_number"])
    print("Validation:", result["validation_status"])
    print("Errors:", result["errors"])
    print("Calculated total:", result["calculated_total"])
    print("Calculated subtotal:", result["calculated_subtotal"])

print("\n" + "=" * 50)
print("Testing an intentionally incorrect invoice")

incorrect_invoice = {
    "invoice_number": "INV-TEST-999",
    "subtotal": 1000,
    "tax": 150,
    "total": 1200,
    "line_items": [
        {
            "description": "Office Paper",
            "quantity": 10,
            "unit_price": 100
        }
    ]
}

result = validate_invoice(incorrect_invoice)

print("Invoice:", incorrect_invoice["invoice_number"])
print("Validation:", result["validation_status"])
print("Is valid:", result["is_valid"])
print("Errors:", result["errors"])


print("\n" + "=" * 50)
print("Testing missing invoice fields")

incomplete_invoice = {
    "invoice_number": "INV-TEST-100",
    "invoice_date": "",
    "supplier": "ABC Supplies Ltd",
    "customer": "Care Guide",
    "subtotal": 1000,
    "tax": 150,
    "total": 1150,
    "currency": "BDT",
    "line_items": []
}

result = validate_invoice(incomplete_invoice)

print("Validation:", result["validation_status"])
print("Errors:", result["errors"])
