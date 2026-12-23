"""Member 3: Cross-dataset validation of references, amounts, missing payments, and missing deliveries."""

from __future__ import annotations

import argparse
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.cleaning import DEFAULT_ROOT, read_csv_rows
from src.cleaning.calculate_order_amounts import evaluate_payment_discrepancy


def validate_cleaned_datasets(
    orders: list[dict[str, str]],
    order_items: list[dict[str, str]],
    customers: list[dict[str, str]],
    products: list[dict[str, str]],
    payments: list[dict[str, str]],
    deliveries: list[dict[str, str]],
) -> tuple[list[dict[str, str]], Counter]:
    """Perform cross-table referential, financial, and operational checks without dropping discrepancies."""
    customer_ids = {r["customer_id"] for r in customers}
    product_ids = {r["product_id"] for r in products}
    order_ids = {r["order_id"] for r in orders}

    pay_by_order: dict[str, list[dict[str, str]]] = defaultdict(list)
    for p in payments:
        if p["order_id"]:
            pay_by_order[p["order_id"]].append(p)

    del_by_order: dict[str, list[dict[str, str]]] = defaultdict(list)
    for d in deliveries:
        if d["order_id"]:
            del_by_order[d["order_id"]].append(d)

    items_by_order: dict[str, list[dict[str, str]]] = defaultdict(list)
    for item in order_items:
        assert item["order_id"] in order_ids, f"Orphan order_item {item['order_item_id']}"
        if item["product_id"]:
            assert item["product_id"] in product_ids, f"Invalid item product {item['product_id']}"
        items_by_order[item["order_id"]].append(item)

    findings: list[dict[str, str]] = []
    issue_counts: Counter = Counter()

    for order in orders:
        oid = order["order_id"]
        if order["customer_id"]:
            assert order["customer_id"] in customer_ids, f"Invalid customer FK {order['customer_id']}"
        else:
            issue_counts["ORDER_UNKNOWN_CUSTOMER"] += 1

        if any(not it["product_id"] for it in items_by_order[oid]):
            issue_counts["ORDER_UNKNOWN_PRODUCT"] += 1

        ps = pay_by_order[oid]
        ds = del_by_order[oid]
        success_amts = [p["payment_amount"] for p in ps if p["payment_status"] == "successful"]

        pay_sum, diff_str, mismatch = evaluate_payment_discrepancy(order["total_amount"], success_amts)

        order_issues = []
        if not ps:
            order_issues.append("ORDER_WITHOUT_PAYMENT")
        if not ds:
            order_issues.append("ORDER_WITHOUT_DELIVERY")
        if mismatch:
            order_issues.append("PAYMENT_AMOUNT_MISMATCH")
        if order["order_status"] == "cancelled" and success_amts:
            order_issues.append("CANCELLED_ORDER_WITH_SUCCESSFUL_PAYMENT")
        if success_amts and not ds:
            order_issues.append("PAID_ORDER_WITHOUT_DELIVERY")
        if order["order_status"] == "cancelled" and any(d["delivery_status"] == "delivered" for d in ds):
            order_issues.append("CANCELLED_ORDER_DELIVERED")
        if not order["total_amount"]:
            order_issues.append("UNVERIFIABLE_ORDER_AMOUNT")
        if ps and not success_amts:
            order_issues.append("PAYMENT_PRESENT_NO_SUCCESSFUL_PAYMENT")

        for code in order_issues:
            issue_counts[code] += 1
            findings.append(
                {
                    "entity_type": "order",
                    "entity_id": oid,
                    "source_system": order["source_system"],
                    "issue_code": code,
                    "order_total_amount": order["total_amount"],
                    "successful_payment_sum": pay_sum,
                    "amount_difference": diff_str,
                    "detail": f"order_status={order['order_status']}; payments={len(ps)}; deliveries={len(ds)}",
                }
            )

    for p in payments:
        if not p["order_id"]:
            issue_counts["PAYMENT_WITHOUT_ORDER"] += 1
            findings.append(
                {
                    "entity_type": "payment",
                    "entity_id": p["payment_id"],
                    "source_system": "website" if p["order_reference_raw"].startswith("WEB") else "mobile",
                    "issue_code": "PAYMENT_WITHOUT_ORDER",
                    "order_total_amount": "",
                    "successful_payment_sum": p["payment_amount"],
                    "amount_difference": "",
                    "detail": f"order_reference_raw={p['order_reference_raw']}",
                }
            )

    for d in deliveries:
        if not d["order_id"]:
            issue_counts["DELIVERY_WITHOUT_ORDER"] += 1
            findings.append(
                {
                    "entity_type": "delivery",
                    "entity_id": d["delivery_id"],
                    "source_system": "website" if d["order_reference_raw"].startswith("WEB") else "mobile",
                    "issue_code": "DELIVERY_WITHOUT_ORDER",
                    "order_total_amount": "",
                    "successful_payment_sum": "",
                    "amount_difference": "",
                    "detail": f"order_reference_raw={d['order_reference_raw']}",
                }
            )

    return findings, issue_counts


def main(root: Path = DEFAULT_ROOT) -> Counter:
    """Validate cleaned CSV files on disk."""
    clean_dir = root / "data" / "cleaned"
    findings, counts = validate_cleaned_datasets(
        orders=read_csv_rows(clean_dir / "orders_clean.csv"),
        order_items=read_csv_rows(clean_dir / "order_items_clean.csv"),
        customers=read_csv_rows(clean_dir / "customers_clean.csv"),
        products=read_csv_rows(clean_dir / "products_clean.csv"),
        payments=read_csv_rows(clean_dir / "payments_clean.csv"),
        deliveries=read_csv_rows(clean_dir / "deliveries_clean.csv"),
    )
    print(f"Cross-dataset validation complete: {len(findings)} findings | counts={dict(counts)}")
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Validate cleaned datasets and cross-references.")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    args = parser.parse_args()
    main(args.root.resolve())
