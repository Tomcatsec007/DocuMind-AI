
from backend.extractors.csv_extractor import extract_csv


sample_files = [
    "test_samples/invoice_1001.csv",
    "test_samples/invoice_1002.csv",
    "test_samples/invoice_1003.csv"
]

for file_path in sample_files:

    print("\n" + "=" * 50)
    print(f"Processing: {file_path}")

    try:
        result = extract_csv(file_path)

        print("Invoice Number:", result["invoice_number"])
        print("Supplier:", result["supplier"])
        print("Subtotal:", result["subtotal"])
        print("Tax:", result["tax"])
        print("Total:", result["total"])
        print("Currency:", result["currency"])

        print("Extraction: SUCCESS")

    except Exception as error:
        print("Extraction: FAILED")
        print("Error:", error)
