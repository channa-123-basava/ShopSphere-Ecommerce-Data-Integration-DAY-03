from pathlib import Path
import csv

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = {
    "website_orders.csv": ["website_order_id", "customer_id", "product_id", "order_date", "quantity", "unit_price", "order_status"],
    "mobile_orders.csv": ["mobile_order_id", "customer_mobile", "item_code", "purchase_date", "item_quantity", "selling_price", "status"],
    "customers.csv": ["customer_id", "customer_name", "email", "mobile_number", "city", "registration_date"],
    "products.csv": ["product_id", "product_name", "category", "brand", "unit_price", "stock_quantity"],
    "payments.csv": ["payment_id", "order_reference", "payment_date", "payment_method", "payment_amount", "payment_status"],
    "deliveries.csv": ["delivery_id", "order_reference", "courier_partner", "dispatch_date", "delivery_date", "delivery_status"],
}

def read_header(path):
    with path.open(newline="", encoding="utf-8") as f:
        return next(csv.reader(f))

def main():
    errors=[]
    for filename, expected in EXPECTED.items():
        path=ROOT/"data"/"raw"/filename
        if not path.exists():
            errors.append(f"Missing {path.relative_to(ROOT)}")
            continue
        actual=read_header(path)
        if actual != expected:
            errors.append(f"Column mismatch in {filename}: {actual}")
        with path.open(newline="", encoding="utf-8") as f:
            count=sum(1 for _ in csv.DictReader(f))
        print(f"{filename}: {count} rows | columns OK" if actual==expected else f"{filename}: {count} rows")
    for filename in ["product_id_crosswalk.csv", "customer_identity_crosswalk.csv", "city_standardization.csv", "known_test_scenarios.csv"]:
        if not (ROOT/"data"/"reference"/filename).exists():
            errors.append(f"Missing reference file: {filename}")
    if errors:
        print("STARTER DATA CHECK: FAIL")
        for e in errors: print(" -", e)
        raise SystemExit(1)
    print("STARTER DATA CHECK: PASS")

if __name__ == "__main__":
    main()
