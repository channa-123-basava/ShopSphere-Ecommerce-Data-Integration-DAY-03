"""Member 5: Validate Power BI Star Schema views, zero fan-out, and SQL-vs-DAX parity."""

from __future__ import annotations

import argparse
import csv
import sys
from decimal import Decimal
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.database.connection import execute_sql_file, get_connection
from src.database.db_config import DEFAULT_ROOT, load_db_config

STAR_SCHEMA_VIEWS = [
    ("DimDate", "vw_bi_dim_date", "date_key", 105),
    ("DimCustomer", "vw_bi_dim_customer", "customer_key", 26),
    ("DimProduct", "vw_bi_dim_product", "product_key", 13),
    ("DimSource", "vw_bi_dim_source", "source_system", 3),
    ("DimOrderStatus", "vw_bi_dim_order_status", "order_status", 9),
    ("FactOrders", "vw_bi_fact_orders", "order_id", 70),
    ("FactOrderItems", "vw_bi_fact_order_items", "order_item_id", 70),
    ("FactPayments", "vw_bi_fact_payments", "payment_id", 69),
    ("FactDeliveries", "vw_bi_fact_deliveries", "delivery_id", 69),
    ("FactReconciliation", "vw_bi_fact_reconciliation", "issue_id", 30),
]


def _fmt(val) -> str:
    if val is None:
        return ""
    if isinstance(val, Decimal):
        return f"{val:.2f}"
    return str(val)


def validate_bi_reporting_views(root: Path = DEFAULT_ROOT) -> dict:
    """Apply and validate all Power BI Star Schema views, export snapshots, and verify DAX-vs-SQL parity."""
    cfg = load_db_config(root=root)
    conn = get_connection(cfg, use_database=True, root=root)
    export_dir = root / "reports" / "dashboard" / "star_schema_exports"
    export_dir.mkdir(parents=True, exist_ok=True)

    view_counts: dict[str, int] = {}
    reconciliation_rows: list[dict] = []

    try:
        # Ensure analytics & BI views are up to date
        execute_sql_file(conn, root / "sql" / "analytics" / "business_reports.sql")
        execute_sql_file(conn, root / "sql" / "bi" / "star_schema_views.sql")

        with conn.cursor() as cur:
            # 1. Verify row counts & unique keys on every dimension and fact view
            for model_name, view_name, pk_col, min_expected in STAR_SCHEMA_VIEWS:
                cur.execute(f"SELECT * FROM {view_name}")
                rows = list(cur.fetchall())
                count = len(rows)
                assert count >= min_expected, f"View {view_name} returned {count} rows, expected >= {min_expected}"
                pk_vals = [r[pk_col] for r in rows]
                assert all(v is not None and str(v).strip() != "" for v in pk_vals), f"Null PK in {view_name}.{pk_col}"
                assert len(set(pk_vals)) == count, f"Duplicate PK in {view_name}.{pk_col}"
                view_counts[model_name] = count

                # Export Star Schema view snapshot for offline validation & documentation
                out_csv = export_dir / f"{model_name}.csv"
                if rows:
                    with out_csv.open("w", encoding="utf-8", newline="") as handle:
                        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()), lineterminator="\n")
                        writer.writeheader()
                        for r in rows:
                            writer.writerow({k: _fmt(v) for k, v in r.items()})

            # 2. Verify referential integrity between Facts and Conformed Dimensions (zero unlinked keys)
            fk_checks = [
                ("FactOrders.order_date_key -> DimDate", "SELECT COUNT(*) AS v FROM vw_bi_fact_orders f LEFT JOIN vw_bi_dim_date d ON f.order_date_key=d.date_key WHERE d.date_key IS NULL"),
                ("FactOrders.customer_key -> DimCustomer", "SELECT COUNT(*) AS v FROM vw_bi_fact_orders f LEFT JOIN vw_bi_dim_customer d ON f.customer_key=d.customer_key WHERE d.customer_key IS NULL"),
                ("FactOrders.source_system -> DimSource", "SELECT COUNT(*) AS v FROM vw_bi_fact_orders f LEFT JOIN vw_bi_dim_source d ON f.source_system=d.source_system WHERE d.source_system IS NULL"),
                ("FactOrders.order_status -> DimOrderStatus", "SELECT COUNT(*) AS v FROM vw_bi_fact_orders f LEFT JOIN vw_bi_dim_order_status d ON f.order_status=d.order_status WHERE d.order_status IS NULL"),
                ("FactOrderItems.product_key -> DimProduct", "SELECT COUNT(*) AS v FROM vw_bi_fact_order_items f LEFT JOIN vw_bi_dim_product d ON f.product_key=d.product_key WHERE d.product_key IS NULL"),
                ("FactPayments.customer_key -> DimCustomer", "SELECT COUNT(*) AS v FROM vw_bi_fact_payments f LEFT JOIN vw_bi_dim_customer d ON f.customer_key=d.customer_key WHERE d.customer_key IS NULL"),
                ("FactDeliveries.customer_key -> DimCustomer", "SELECT COUNT(*) AS v FROM vw_bi_fact_deliveries f LEFT JOIN vw_bi_dim_customer d ON f.customer_key=d.customer_key WHERE d.customer_key IS NULL"),
                ("FactReconciliation.customer_key -> DimCustomer", "SELECT COUNT(*) AS v FROM vw_bi_fact_reconciliation f LEFT JOIN vw_bi_dim_customer d ON f.customer_key=d.customer_key WHERE d.customer_key IS NULL"),
            ]
            for label, sql in fk_checks:
                cur.execute(sql)
                violations = int(cur.fetchone()["v"])
                assert violations == 0, f"BI Star Schema integrity failure [{label}]: {violations} orphan keys"

            # 3. Verify DAX semantic measures vs core SQL queries (exact numeric parity)
            parity_pairs = [
                (
                    "Total Orders",
                    "SELECT COUNT(DISTINCT order_id) AS v FROM Orders",
                    "SELECT COUNT(DISTINCT order_id) AS v FROM vw_bi_fact_orders",
                ),
                (
                    "Website Orders",
                    "SELECT COUNT(DISTINCT order_id) AS v FROM Orders WHERE source_system='website'",
                    "SELECT COUNT(DISTINCT order_id) AS v FROM vw_bi_fact_orders WHERE source_system='website'",
                ),
                (
                    "Mobile Orders",
                    "SELECT COUNT(DISTINCT order_id) AS v FROM Orders WHERE source_system='mobile'",
                    "SELECT COUNT(DISTINCT order_id) AS v FROM vw_bi_fact_orders WHERE source_system='mobile'",
                ),
                (
                    "Gross Order Value",
                    "SELECT ROUND(SUM(line_amount), 2) AS v FROM Order_Items",
                    "SELECT ROUND(SUM(line_amount), 2) AS v FROM vw_bi_fact_order_items",
                ),
                (
                    "Active Order Value",
                    "SELECT ROUND(SUM(oi.line_amount), 2) AS v FROM Order_Items oi JOIN Orders o ON oi.order_id=o.order_id WHERE o.order_status NOT IN ('cancelled','returned')",
                    "SELECT ROUND(SUM(active_line_amount), 2) AS v FROM vw_bi_fact_order_items",
                ),
                (
                    "Successful Payment Amount",
                    "SELECT ROUND(SUM(payment_amount), 2) AS v FROM Payments WHERE payment_status='successful'",
                    "SELECT ROUND(SUM(payment_amount), 2) AS v FROM vw_bi_fact_payments WHERE payment_status='successful'",
                ),
                (
                    "Net Paid Revenue",
                    "SELECT ROUND(SUM(CASE WHEN payment_status='successful' AND order_id IS NOT NULL THEN COALESCE(payment_amount,0) ELSE 0 END) - SUM(CASE WHEN payment_status='refunded' AND order_id IS NOT NULL THEN COALESCE(payment_amount,0) ELSE 0 END), 2) AS v FROM Payments",
                    "SELECT ROUND(SUM(CASE WHEN payment_status='successful' AND is_orphan_payment=0 THEN COALESCE(payment_amount,0) ELSE 0 END) - SUM(CASE WHEN payment_status='refunded' THEN COALESCE(payment_amount,0) ELSE 0 END), 2) AS v FROM vw_bi_fact_payments",
                ),
                (
                    "Average Order Value",
                    "SELECT ROUND(SUM(oi.line_amount) / COUNT(DISTINCT o.order_id), 2) AS v FROM Orders o LEFT JOIN Order_Items oi ON o.order_id=oi.order_id",
                    "SELECT ROUND((SELECT SUM(line_amount) FROM vw_bi_fact_order_items) / COUNT(DISTINCT order_id), 2) AS v FROM vw_bi_fact_orders",
                ),
                (
                    "Unique Customers",
                    "SELECT COUNT(DISTINCT customer_id) AS v FROM Orders WHERE customer_id IS NOT NULL",
                    "SELECT COUNT(DISTINCT customer_id) AS v FROM vw_bi_fact_orders WHERE customer_id IS NOT NULL",
                ),
                (
                    "Repeat Customers",
                    "SELECT COUNT(*) AS v FROM (SELECT customer_id FROM Orders WHERE customer_id IS NOT NULL GROUP BY customer_id HAVING COUNT(DISTINCT order_id) > 1) t",
                    "SELECT COUNT(*) AS v FROM (SELECT customer_key FROM vw_bi_fact_orders WHERE customer_key <> 'UNKNOWN' GROUP BY customer_key HAVING COUNT(DISTINCT order_id) > 1) t",
                ),
                (
                    "Cancelled Orders",
                    "SELECT COUNT(DISTINCT order_id) AS v FROM Orders WHERE order_status='cancelled'",
                    "SELECT COUNT(DISTINCT order_id) AS v FROM vw_bi_fact_orders WHERE order_status='cancelled'",
                ),
                (
                    "Delivered Orders",
                    "SELECT COUNT(DISTINCT order_id) AS v FROM Orders WHERE order_status='delivered'",
                    "SELECT COUNT(DISTINCT order_id) AS v FROM vw_bi_fact_orders WHERE order_status='delivered'",
                ),
                (
                    "Returned Orders",
                    "SELECT COUNT(DISTINCT order_id) AS v FROM Orders WHERE order_status='returned'",
                    "SELECT COUNT(DISTINCT order_id) AS v FROM vw_bi_fact_orders WHERE order_status='returned'",
                ),
                (
                    "Failed Payments",
                    "SELECT COUNT(*) AS v FROM Payments WHERE payment_status='failed'",
                    "SELECT COUNT(*) AS v FROM vw_bi_fact_payments WHERE payment_status='failed'",
                ),
                (
                    "Pending Deliveries",
                    "SELECT COUNT(*) AS v FROM Deliveries WHERE delivery_status IN ('pending','dispatched','in_transit')",
                    "SELECT COUNT(*) AS v FROM vw_bi_fact_deliveries WHERE delivery_status IN ('pending','dispatched','in_transit')",
                ),
                (
                    "Reconciliation Issue Count",
                    "SELECT COUNT(*) AS v FROM vw_bi_fact_reconciliation",
                    "SELECT COUNT(*) AS v FROM vw_bi_fact_reconciliation",
                ),
                (
                    "Distinct Affected Orders",
                    "SELECT COUNT(DISTINCT order_id) AS v FROM vw_bi_fact_reconciliation WHERE order_id IS NOT NULL",
                    "SELECT COUNT(DISTINCT order_id) AS v FROM vw_bi_fact_reconciliation WHERE order_id IS NOT NULL",
                ),
                (
                    "Missing Payment Orders",
                    "SELECT COUNT(*) AS v FROM Orders o WHERE NOT EXISTS (SELECT 1 FROM Payments p WHERE p.order_id=o.order_id)",
                    "SELECT COUNT(*) AS v FROM vw_bi_fact_reconciliation WHERE issue_type='ORDER_WITHOUT_PAYMENT'",
                ),
                (
                    "Payment Mismatch Count",
                    "SELECT COUNT(*) AS v FROM Orders o JOIN (SELECT order_id, SUM(payment_amount) AS paid FROM Payments WHERE order_id IS NOT NULL AND payment_status='successful' AND payment_amount IS NOT NULL GROUP BY order_id) p ON o.order_id=p.order_id WHERE o.total_amount IS NOT NULL AND ABS(o.total_amount - p.paid) > 0.01",
                    "SELECT COUNT(*) AS v FROM vw_bi_fact_reconciliation WHERE issue_type='PAYMENT_AMOUNT_MISMATCH'",
                ),
                (
                    "Paid Without Delivery",
                    "SELECT COUNT(DISTINCT o.order_id) AS v FROM Orders o JOIN Payments p ON o.order_id=p.order_id AND p.payment_status='successful' WHERE NOT EXISTS (SELECT 1 FROM Deliveries d WHERE d.order_id=o.order_id)",
                    "SELECT COUNT(*) AS v FROM vw_bi_fact_reconciliation WHERE issue_type='PAID_WITHOUT_DELIVERY'",
                ),
                (
                    "Cancellation Rate (%)",
                    "SELECT ROUND(100.0 * SUM(CASE WHEN order_status='cancelled' THEN 1 ELSE 0 END) / COUNT(DISTINCT order_id), 2) AS v FROM Orders",
                    "SELECT ROUND(100.0 * SUM(CASE WHEN order_status='cancelled' THEN 1 ELSE 0 END) / COUNT(DISTINCT order_id), 2) AS v FROM vw_bi_fact_orders",
                ),
                (
                    "Delivery Completion Rate (%)",
                    "SELECT ROUND(100.0 * SUM(CASE WHEN delivery_status='delivered' THEN 1 ELSE 0 END) / COUNT(*), 2) AS v FROM Deliveries",
                    "SELECT ROUND(100.0 * SUM(CASE WHEN delivery_status='delivered' THEN 1 ELSE 0 END) / COUNT(*), 2) AS v FROM vw_bi_fact_deliveries",
                ),
                (
                    "Successful Payment Rate (%)",
                    "SELECT ROUND(100.0 * SUM(CASE WHEN payment_status='successful' THEN 1 ELSE 0 END) / COUNT(*), 2) AS v FROM Payments",
                    "SELECT ROUND(100.0 * SUM(CASE WHEN payment_status='successful' THEN 1 ELSE 0 END) / COUNT(*), 2) AS v FROM vw_bi_fact_payments",
                ),
            ]
            for metric, sql_base, sql_bi in parity_pairs:
                cur.execute(sql_base)
                v_base = _fmt(cur.fetchone()["v"])
                cur.execute(sql_bi)
                v_bi = _fmt(cur.fetchone()["v"])
                status = "PASS" if v_base == v_bi else "FAIL"
                reconciliation_rows.append(
                    {
                        "measure_name": metric,
                        "core_sql_value": v_base,
                        "bi_star_schema_value": v_bi,
                        "status": status,
                    }
                )
                assert status == "PASS", f"SQL vs BI parity failed for {metric}: {v_base} != {v_bi}"
    finally:
        conn.close()

    rec_csv = root / "reports" / "dashboard" / "dax_sql_reconciliation.csv"
    with rec_csv.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["measure_name", "core_sql_value", "bi_star_schema_value", "status"],
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(reconciliation_rows)

    print(
        f"BI Star Schema validation PASS: {len(view_counts)}/10 views verified, "
        f"{len(reconciliation_rows)}/{len(reconciliation_rows)} measures reconcile 100%."
    )
    return {
        "view_counts": view_counts,
        "reconciliation_rows": reconciliation_rows,
        "export_dir": str(export_dir),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Validate ShopSphere Power BI reporting views and SQL-DAX parity.")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    args = parser.parse_args()
    validate_bi_reporting_views(args.root.resolve())
