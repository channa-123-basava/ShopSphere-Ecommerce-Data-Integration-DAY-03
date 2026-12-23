"""Member 5: Execute all 17 MySQL business analytics queries and export reports/business/*.csv."""

from __future__ import annotations

import argparse
import csv
import sys
from decimal import Decimal
from pathlib import Path

import yaml

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.database.connection import execute_sql_file, get_connection
from src.database.db_config import DEFAULT_ROOT, load_db_config


def _load_low_stock_threshold(root: Path) -> int:
    contract_path = root / "config" / "project_contract.yaml"
    if contract_path.exists():
        data = yaml.safe_load(contract_path.read_text(encoding="utf-8")) or {}
        return int((data.get("thresholds") or {}).get("low_stock_quantity", 5))
    return 5


def _format_cell(val):
    if val is None:
        return ""
    if isinstance(val, Decimal):
        return f"{val:.2f}"
    return str(val)


def _write_query_csv(path: Path, rows: list[dict], fieldnames: list[str] | None = None) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    if rows:
        cols = fieldnames or list(rows[0].keys())
    else:
        cols = fieldnames or []
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=cols, lineterminator="\n")
        if cols:
            writer.writeheader()
            for r in rows:
                writer.writerow({k: _format_cell(r.get(k)) for k in cols})
    return path


def run_business_analytics(root: Path = DEFAULT_ROOT) -> dict:
    """Create/refresh BI analytics views in MySQL and export all required business CSV reports."""
    cfg = load_db_config(root=root)
    low_stock_threshold = _load_low_stock_threshold(root)

    # Apply/refresh sql/analytics/business_reports.sql views safely
    conn = get_connection(cfg, use_database=True, root=root)
    try:
        execute_sql_file(conn, root / "sql" / "analytics" / "business_reports.sql")

        queries: dict[str, tuple[str, tuple]] = {
            "sales_summary.csv": (
                """
                SELECT
                  scope,
                  total_orders,
                  website_orders,
                  mobile_orders,
                  unique_known_customers,
                  gross_order_value_inr,
                  active_order_value_inr,
                  order_linked_successful_paid_inr,
                  refunded_amount_inr,
                  net_paid_revenue_inr,
                  average_order_value_inr
                FROM vw_report_sales_summary
                """,
                (),
            ),
            "sales_by_source.csv": (
                """
                SELECT
                  source_system,
                  total_orders,
                  delivered_orders,
                  cancelled_orders,
                  returned_orders,
                  total_units,
                  gross_order_value_inr,
                  active_order_value_inr,
                  successful_paid_inr,
                  refunded_inr,
                  net_paid_revenue_inr,
                  average_order_value_inr
                FROM vw_report_sales_by_source
                """,
                (),
            ),
            "revenue_by_month.csv": (
                """
                SELECT
                  order_month,
                  total_orders,
                  website_orders,
                  mobile_orders,
                  gross_order_value_inr,
                  active_order_value_inr,
                  successful_paid_inr,
                  refunded_inr,
                  net_paid_revenue_inr
                FROM vw_report_revenue_by_month
                """,
                (),
            ),
            "daily_revenue.csv": (
                """
                SELECT
                  order_date,
                  total_orders,
                  website_orders,
                  mobile_orders,
                  gross_order_value_inr,
                  active_order_value_inr,
                  net_paid_revenue_inr
                FROM vw_report_daily_revenue
                """,
                (),
            ),
            "sales_by_category.csv": (
                """
                SELECT
                  category,
                  distinct_orders,
                  total_units_sold,
                  gross_sales_inr,
                  active_sales_inr
                FROM vw_report_sales_by_category
                """,
                (),
            ),
            "top_products.csv": (
                """
                SELECT
                  product_id,
                  product_name,
                  category,
                  brand,
                  catalog_unit_price_inr,
                  stock_quantity,
                  distinct_orders,
                  total_units_sold,
                  total_sales_inr
                FROM vw_report_top_products
                """,
                (),
            ),
            "top_customers.csv": (
                """
                SELECT
                  customer_id,
                  customer_name,
                  city,
                  total_orders,
                  total_units,
                  total_purchase_value_inr,
                  net_paid_revenue_inr
                FROM vw_report_top_customers
                """,
                (),
            ),
            "city_wise_sales.csv": (
                """
                SELECT
                  city,
                  total_orders,
                  unique_customers,
                  gross_order_value_inr,
                  active_order_value_inr,
                  net_paid_revenue_inr
                FROM vw_report_city_wise_sales
                """,
                (),
            ),
            "payment_summary.csv": (
                """
                SELECT
                  payment_method,
                  total_transactions,
                  successful_count,
                  failed_count,
                  pending_count,
                  refunded_count,
                  successful_amount_inr,
                  pending_amount_inr,
                  refunded_amount_inr,
                  success_rate_pct
                FROM vw_report_payment_summary
                """,
                (),
            ),
            "failed_payments.csv": (
                """
                SELECT
                  payment_id,
                  order_id,
                  order_reference_raw,
                  source_system,
                  customer_id,
                  payment_date,
                  payment_method,
                  payment_amount,
                  payment_status,
                  order_status
                FROM vw_report_failed_payments
                """,
                (),
            ),
            "order_status_summary.csv": (
                """
                SELECT
                  order_status,
                  total_orders,
                  pct_of_orders,
                  gross_order_value_inr,
                  net_paid_revenue_inr
                FROM vw_report_order_status_summary
                """,
                (),
            ),
            "delivery_summary.csv": (
                """
                SELECT
                  dimension_source,
                  status_label,
                  record_count
                FROM vw_report_delivery_summary
                """,
                (),
            ),
            "pending_deliveries.csv": (
                """
                SELECT
                  d.delivery_id,
                  d.order_id,
                  d.order_reference_raw,
                  o.source_system,
                  o.order_status,
                  d.courier_partner,
                  d.dispatch_date,
                  d.delivery_date,
                  d.delivery_status
                FROM Deliveries d
                LEFT JOIN Orders o ON d.order_id = o.order_id
                WHERE d.delivery_status IN ('pending', 'dispatched', 'in_transit')
                ORDER BY d.dispatch_date, d.delivery_id
                """,
                (),
            ),
            "cancelled_orders.csv": (
                """
                SELECT
                  order_id,
                  source_system,
                  source_order_id,
                  customer_id,
                  order_date,
                  order_total_amount_inr,
                  successful_paid_inr,
                  delivery_statuses,
                  order_status
                FROM vw_bi_order_financials
                WHERE order_status = 'cancelled'
                ORDER BY order_date, order_id
                """,
                (),
            ),
            "delivered_vs_returned.csv": (
                """
                SELECT
                  dimension_source,
                  status_label,
                  record_count
                FROM vw_report_delivery_summary
                WHERE status_label IN ('delivered', 'returned')
                ORDER BY dimension_source, status_label
                """,
                (),
            ),
            "repeat_customers.csv": (
                """
                SELECT
                  customer_id,
                  customer_name,
                  city,
                  order_count,
                  total_units,
                  total_order_value_inr,
                  net_paid_revenue_inr
                FROM vw_report_repeat_customers
                """,
                (),
            ),
            "low_stock_high_sales.csv": (
                """
                SELECT
                  p.product_id,
                  p.product_name,
                  p.category,
                  p.brand,
                  p.stock_quantity,
                  CASE
                    WHEN p.stock_quantity IS NULL THEN 'CRITICAL_UNKNOWN_STOCK'
                    WHEN p.stock_quantity <= %s THEN 'HIGH_LOW_STOCK'
                    ELSE 'NORMAL'
                  END AS stock_risk,
                  CAST(COALESCE(SUM(oi.quantity), 0) AS SIGNED) AS total_units_sold,
                  ROUND(COALESCE(SUM(oi.line_amount), 0), 2) AS total_sales_inr
                FROM Products p
                LEFT JOIN Order_Items oi ON p.product_id = oi.product_id
                WHERE p.stock_quantity IS NULL OR p.stock_quantity <= %s
                GROUP BY p.product_id, p.product_name, p.category, p.brand, p.stock_quantity
                ORDER BY p.stock_quantity IS NULL DESC, p.stock_quantity ASC, total_sales_inr DESC
                """,
                (low_stock_threshold, low_stock_threshold),
            ),
            "payment_mismatch_analysis.csv": (
                """
                SELECT
                  order_id,
                  source_system,
                  order_date,
                  order_status,
                  expected_order_amount_inr,
                  successful_payment_amount_inr,
                  difference_inr,
                  payment_methods,
                  delivery_statuses
                FROM vw_report_payment_mismatch_analysis
                """,
                (),
            ),
        }

        out_dir = root / "reports" / "business"
        results: dict[str, list[dict]] = {}
        written: dict[str, str] = {}

        with conn.cursor() as cur:
            for fname, (sql, params) in queries.items():
                cur.execute(sql, params)
                rows = list(cur.fetchall())
                results[fname] = rows
                fpath = _write_query_csv(out_dir / fname, rows)
                written[fname] = str(fpath)
    finally:
        conn.close()

    # Generate concise Markdown summary
    s = results["sales_summary.csv"][0]
    md = [
        "# ShopSphere Business Intelligence Report (Member 5)",
        "",
        f"- **Database Source:** `{cfg.host}:{cfg.port}/{cfg.database}`",
        f"- **Configured Low-Stock Threshold:** `stock_quantity <= {low_stock_threshold}` (plus `NULL` unknown stock)",
        "",
        "## Headline KPIs",
        f"- **Total Orders:** `{s['total_orders']}` (`website`: `{s['website_orders']}`, `mobile`: `{s['mobile_orders']}`)",
        f"- **Gross Order Value (All 70 Orders):** `INR {s['gross_order_value_inr']}`",
        f"- **Active Order Value (Excl. Cancelled & Returned):** `INR {s['active_order_value_inr']}`",
        f"- **Net Paid Revenue (Order-Linked Successful - Refunded):** `INR {s['net_paid_revenue_inr']}`",
        f"- **Average Order Value (Gross / Total Orders):** `INR {s['average_order_value_inr']}`",
        f"- **Unique Known Customers:** `{s['unique_known_customers']}` | **Repeat Customers (>1 order):** `{len(results['repeat_customers.csv'])}`",
        "",
        "## Exported CSV Reports (`reports/business/`)",
        "| Report CSV | Row Count |",
        "|---|---:|",
    ]
    for fname, rows in results.items():
        md.append(f"| `{fname}` | {len(rows)} |")
    (out_dir / "business_analytics_report.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    print(
        f"Business analytics complete: {len(results)} CSV reports exported to {out_dir} "
        f"(orders={s['total_orders']}, gross=INR {s['gross_order_value_inr']}, net_paid=INR {s['net_paid_revenue_inr']})"
    )
    return {
        "results": results,
        "written_files": written,
        "low_stock_threshold": low_stock_threshold,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Generate ShopSphere business analytics CSV reports.")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    args = parser.parse_args()
    run_business_analytics(args.root.resolve())
