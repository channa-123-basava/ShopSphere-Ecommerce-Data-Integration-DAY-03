"""Member 3: Execute complete cleaning pipeline and generate quarantine and quality reports."""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.cleaning import DEFAULT_ROOT, QUARANTINE_FIELDS, read_csv_rows, write_csv_rows
from src.cleaning.clean_customers import CUSTOMER_CLEAN_FIELDS, clean_customers
from src.cleaning.clean_deliveries import DELIVERIES_CLEAN_FIELDS, clean_deliveries
from src.cleaning.clean_orders import ORDER_ITEMS_CLEAN_FIELDS, ORDERS_CLEAN_FIELDS, clean_orders
from src.cleaning.clean_payments import PAYMENTS_CLEAN_FIELDS, clean_payments
from src.cleaning.clean_products import PRODUCT_CLEAN_FIELDS, clean_products
from src.cleaning.validate_records import validate_cleaned_datasets


def run_cleaning_pipeline(root: Path = DEFAULT_ROOT) -> dict:
    """Run all Member 3 cleaners, save cleaned/quarantined outputs, and write data quality reports."""
    cleaned_dir = root / "data" / "cleaned"
    quarantine_dir = root / "data" / "quarantine"
    report_dir = root / "reports" / "data_quality"

    customers, cust_q, cust_stats = clean_customers(root)
    products, prod_q, prod_stats = clean_products(root)

    valid_cust_ids = {r["customer_id"] for r in customers}
    valid_prod_ids = {r["product_id"] for r in products}
    orders, order_items, ord_q, ord_stats = clean_orders(root, valid_cust_ids, valid_prod_ids)

    valid_order_ids = {r["order_id"] for r in orders}
    payments, pay_q, pay_stats = clean_payments(root, valid_order_ids)
    deliveries, delv_q, delv_stats = clean_deliveries(root, valid_order_ids)

    # Also capture exact raw order duplicates from raw website/mobile files in quarantine audit
    raw_web = read_csv_rows(root / "data" / "raw" / "website_orders.csv")
    raw_mob = read_csv_rows(root / "data" / "raw" / "mobile_orders.csv")
    from src.cleaning import deduplicate_by_key

    _, web_dup_q = deduplicate_by_key(raw_web, lambda r: r.get("website_order_id", ""), "website_orders.csv")
    _, mob_dup_q = deduplicate_by_key(raw_mob, lambda r: r.get("mobile_order_id", ""), "mobile_orders.csv")

    all_ord_q = web_dup_q + mob_dup_q + ord_q
    all_rejected = cust_q + prod_q + all_ord_q + pay_q + delv_q

    # Write cleaned datasets to data/cleaned/
    write_csv_rows(cleaned_dir / "customers_clean.csv", CUSTOMER_CLEAN_FIELDS, customers)
    write_csv_rows(cleaned_dir / "products_clean.csv", PRODUCT_CLEAN_FIELDS, products)
    write_csv_rows(cleaned_dir / "orders_clean.csv", ORDERS_CLEAN_FIELDS, orders)
    write_csv_rows(cleaned_dir / "order_items_clean.csv", ORDER_ITEMS_CLEAN_FIELDS, order_items)
    write_csv_rows(cleaned_dir / "payments_clean.csv", PAYMENTS_CLEAN_FIELDS, payments)
    write_csv_rows(cleaned_dir / "deliveries_clean.csv", DELIVERIES_CLEAN_FIELDS, deliveries)

    # Write quarantine datasets
    write_csv_rows(quarantine_dir / "rejected_records.csv", QUARANTINE_FIELDS, all_rejected)
    write_csv_rows(quarantine_dir / "customers_quarantine.csv", QUARANTINE_FIELDS, cust_q)
    write_csv_rows(quarantine_dir / "products_quarantine.csv", QUARANTINE_FIELDS, prod_q)
    write_csv_rows(quarantine_dir / "orders_quarantine.csv", QUARANTINE_FIELDS, all_ord_q)
    write_csv_rows(quarantine_dir / "payments_quarantine.csv", QUARANTINE_FIELDS, pay_q)
    write_csv_rows(quarantine_dir / "deliveries_quarantine.csv", QUARANTINE_FIELDS, delv_q)

    # Run cross-dataset validation
    findings, issue_counts = validate_cleaned_datasets(
        orders, order_items, customers, products, payments, deliveries
    )

    raw_orders_total = len(raw_web) + len(raw_mob)
    summary_rows = [
        {
            "dataset": "customers",
            "raw_rows": cust_stats["raw_rows"],
            "clean_rows": cust_stats["clean_rows"],
            "removed_or_merged_rows": cust_stats["removed_or_merged_rows"],
            "field_rejections_nullified": cust_stats["field_rejections_nullified"],
            "quarantine_records": len(cust_q),
            "variance": cust_stats["raw_rows"] - cust_stats["clean_rows"] - cust_stats["removed_or_merged_rows"],
        },
        {
            "dataset": "products",
            "raw_rows": prod_stats["raw_rows"],
            "clean_rows": prod_stats["clean_rows"],
            "removed_or_merged_rows": prod_stats["removed_or_merged_rows"],
            "field_rejections_nullified": prod_stats["field_rejections_nullified"],
            "quarantine_records": len(prod_q),
            "variance": prod_stats["raw_rows"] - prod_stats["clean_rows"] - prod_stats["removed_or_merged_rows"],
        },
        {
            "dataset": "orders (website+mobile)",
            "raw_rows": raw_orders_total,
            "clean_rows": ord_stats["clean_rows"],
            "removed_or_merged_rows": raw_orders_total - ord_stats["clean_rows"],
            "field_rejections_nullified": ord_stats["field_rejections_nullified"],
            "quarantine_records": len(all_ord_q),
            "variance": raw_orders_total - ord_stats["clean_rows"] - (raw_orders_total - ord_stats["clean_rows"]),
        },
        {
            "dataset": "order_items",
            "raw_rows": ord_stats["raw_rows"],
            "clean_rows": ord_stats["clean_item_rows"],
            "removed_or_merged_rows": 0,
            "field_rejections_nullified": 0,
            "quarantine_records": 0,
            "variance": 0,
        },
        {
            "dataset": "payments",
            "raw_rows": pay_stats["raw_rows"],
            "clean_rows": pay_stats["clean_rows"],
            "removed_or_merged_rows": pay_stats["removed_or_merged_rows"],
            "field_rejections_nullified": pay_stats["field_rejections_nullified"],
            "quarantine_records": len(pay_q),
            "variance": pay_stats["raw_rows"] - pay_stats["clean_rows"] - pay_stats["removed_or_merged_rows"],
        },
        {
            "dataset": "deliveries",
            "raw_rows": delv_stats["raw_rows"],
            "clean_rows": delv_stats["clean_rows"],
            "removed_or_merged_rows": delv_stats["removed_or_merged_rows"],
            "field_rejections_nullified": delv_stats["field_rejections_nullified"],
            "quarantine_records": len(delv_q),
            "variance": delv_stats["raw_rows"] - delv_stats["clean_rows"] - delv_stats["removed_or_merged_rows"],
        },
    ]

    write_csv_rows(
        report_dir / "cleaning_summary.csv",
        [
            "dataset",
            "raw_rows",
            "clean_rows",
            "removed_or_merged_rows",
            "field_rejections_nullified",
            "quarantine_records",
            "variance",
        ],
        summary_rows,
    )
    write_csv_rows(report_dir / "rejected_records.csv", QUARANTINE_FIELDS, all_rejected)

    reason_counts = Counter(r["rejection_reason"] for r in all_rejected)
    dq_rows = [
        {"category": "quarantine_reason", "metric": k, "count": v}
        for k, v in sorted(reason_counts.items())
    ] + [
        {"category": "cross_table_validation", "metric": k, "count": v}
        for k, v in sorted(issue_counts.items())
    ]
    write_csv_rows(report_dir / "data_quality_report.csv", ["category", "metric", "count"], dq_rows)

    md_lines = [
        "# ShopSphere Data Cleaning & Quality Report (Member 3)",
        "",
        "## Execution Command",
        "```bash",
        "python src/cleaning/generate_data_quality_report.py",
        "```",
        "",
        "## Cleaning Summary (Raw -> Cleaned -> Quarantine)",
        "| Dataset | Raw Rows | Clean Rows | Removed / Merged | Nullified Field Rejects | Quarantine Entries | Variance |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for row in summary_rows:
        md_lines.append(
            f"| `{row['dataset']}` | {row['raw_rows']} | {row['clean_rows']} | "
            f"{row['removed_or_merged_rows']} | {row['field_rejections_nullified']} | "
            f"{row['quarantine_records']} | {row['variance']} |"
        )
    md_lines.extend(
        [
            "",
            "## Quarantine Breakdown by Rejection Reason",
            "| Rejection Reason | Count |",
            "|---|---:|",
        ]
    )
    for k, v in sorted(reason_counts.items()):
        md_lines.append(f"| `{k}` | {v} |")
    md_lines.extend(
        [
            "",
            "## Cross-Dataset Validation Checks (Preserved for Reconciliation)",
            "| Check / Anomaly | Count |",
            "|---|---:|",
        ]
    )
    for k, v in sorted(issue_counts.items()):
        md_lines.append(f"| `{k}` | {v} |")
    (report_dir / "data_quality_report.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    print("Member 3 cleaning complete:")
    for row in summary_rows:
        print(
            f"  {row['dataset']:24s} raw={row['raw_rows']:3d} clean={row['clean_rows']:3d} "
            f"removed/merged={row['removed_or_merged_rows']:2d} field_rejects={row['field_rejections_nullified']:2d}"
        )
    return {
        "customers": customers,
        "products": products,
        "orders": orders,
        "order_items": order_items,
        "payments": payments,
        "deliveries": deliveries,
        "rejected": all_rejected,
        "summary": summary_rows,
        "issue_counts": dict(issue_counts),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run full Member 3 cleaning pipeline.")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    args = parser.parse_args()
    run_cleaning_pipeline(args.root.resolve())
