"""Member 2: Validate integrated mappings, schema contract, determinism, and foreign keys."""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.integration import DEFAULT_ROOT, UNIFIED_ORDER_FIELDS, read_csv_rows
from src.integration.integrate_orders import integrate_all_orders


def validate_all_mappings(root: Path = DEFAULT_ROOT) -> dict:
    """Validate Member 2 outputs against fixed integration contract."""
    processed = root / "data" / "processed"
    required = [
        "unified_orders.csv",
        "customer_mapping_output.csv",
        "product_mapping_output.csv",
        "integration_exceptions.csv",
    ]
    for fname in required:
        path = processed / fname
        assert path.exists(), f"Missing integration output: {path}"

    orders = read_csv_rows(processed / "unified_orders.csv")
    cust_map = read_csv_rows(processed / "customer_mapping_output.csv")
    prod_map = read_csv_rows(processed / "product_mapping_output.csv")
    exceptions = read_csv_rows(processed / "integration_exceptions.csv")

    assert orders and list(orders[0].keys()) == UNIFIED_ORDER_FIELDS, "unified_orders.csv schema mismatch"
    assert len(orders) == 70, f"Expected 70 unified orders, got {len(orders)}"
    assert len({r["order_id"] for r in orders}) == len(orders), "Duplicate order_id found"

    src_counts = Counter(r["source_system"] for r in orders)
    assert src_counts == {"website": 40, "mobile": 30}, f"Unexpected source counts: {src_counts}"

    by_id = {r["order_id"]: r for r in orders}
    assert by_id["WEB-WEB1026"]["customer_id"] == "C003", "C026 alias must resolve to C003"
    assert by_id["MOB-MOB2004"]["customer_id"] == "C012", "Mobile fallback must resolve MOB2004 to C012"
    assert by_id["MOB-MOB2007"]["product_id"] == "PROD101", "ITEM501 must resolve to PROD101"
    assert by_id["WEB-WEB1011"]["customer_id"] == "", "C999 must remain unresolved"
    assert by_id["MOB-MOB2011"]["customer_id"] == "", "9999999999 must remain unresolved"
    assert by_id["WEB-WEB1012"]["product_id"] == "", "PROD999 must remain unresolved"
    assert by_id["MOB-MOB2012"]["product_id"] == "", "ITEM999 must remain unresolved"

    valid_customers = {r["canonical_customer_id"] for r in cust_map if r["mapping_status"] == "matched"}
    valid_products = {r["canonical_product_id"] for r in prod_map if r["in_product_master"] == "true"}
    assert len(valid_customers) == 25, f"Expected 25 canonical customers, got {len(valid_customers)}"
    assert len(valid_products) == 12, f"Expected 12 valid products, got {len(valid_products)}"

    for row in orders:
        if row["customer_id"]:
            assert row["customer_id"] in valid_customers, f"Invalid customer_id {row['customer_id']}"
        if row["product_id"]:
            assert row["product_id"] in valid_products, f"Invalid product_id {row['product_id']}"
        expected_prefix = "WEB-" if row["source_system"] == "website" else "MOB-"
        assert row["order_id"] == f"{expected_prefix}{row['source_order_id']}"

    # Verify idempotency / determinism by running integration twice
    first_bytes = (processed / "unified_orders.csv").read_bytes()
    integrate_all_orders(root)
    second_bytes = (processed / "unified_orders.csv").read_bytes()
    assert first_bytes == second_bytes, "Non-deterministic unified_orders.csv output"

    summary = {
        "unified_orders": len(orders),
        "website_orders": src_counts["website"],
        "mobile_orders": src_counts["mobile"],
        "canonical_customers": len(valid_customers),
        "valid_products": len(valid_products),
        "exceptions_logged": len(exceptions),
        "status": "PASS",
    }
    print(f"VALIDATION PASS: {summary}")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Validate Member 2 integration outputs.")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    args = parser.parse_args()
    validate_all_mappings(args.root.resolve())
