"""Member 5: Execute deterministic order reconciliation against live MySQL 8.0."""

from __future__ import annotations

import argparse
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.database.connection import get_connection
from src.database.db_config import DEFAULT_ROOT, load_db_config
from src.reconciliation.reconciliation_report import write_reconciliation_reports
from src.reconciliation.reconciliation_rules import (
    evaluate_all_reconciliation_rules,
    summarize_reconciliation_issues,
)


def _fetch_reconciliation_inputs(root: Path) -> tuple[dict[str, list[dict]], str]:
    """Read core tables and latest ETL batch timestamp from live MySQL."""
    cfg = load_db_config(root=root)
    conn = get_connection(cfg, use_database=True, root=root)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT order_id, source_order_id, customer_id, source_system, order_date, order_status, total_amount FROM Orders")
            orders = list(cur.fetchall())

            cur.execute("SELECT order_item_id, order_id, product_id, quantity, unit_price, line_amount FROM Order_Items")
            order_items = list(cur.fetchall())

            cur.execute("SELECT payment_id, order_id, order_reference_raw, payment_date, payment_method, payment_amount, payment_status FROM Payments")
            payments = list(cur.fetchall())

            cur.execute("SELECT delivery_id, order_id, order_reference_raw, courier_partner, dispatch_date, delivery_date, delivery_status FROM Deliveries")
            deliveries = list(cur.fetchall())

            cur.execute(
                f"SELECT DATE_FORMAT(MAX(started_at), '%Y-%m-%d %H:%i:%s') AS ts FROM {cfg.staging_database}.etl_batch_audit WHERE status = 'SUCCESS'"
            )
            ts_row = cur.fetchone()
            batch_ts = (ts_row or {}).get("ts") or datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    finally:
        conn.close()

    return {
        "orders": orders,
        "order_items": order_items,
        "payments": payments,
        "deliveries": deliveries,
    }, str(batch_ts)


def run_reconciliation(root: Path = DEFAULT_ROOT, detection_timestamp: str | None = None) -> dict:
    """Run all six reconciliation scenarios against ShopSphere_Ecommerce_DB and write CSV outputs."""
    data, batch_ts = _fetch_reconciliation_inputs(root)
    ts = detection_timestamp or batch_ts

    issues, diagnostics = evaluate_all_reconciliation_rules(
        orders=data["orders"],
        order_items=data["order_items"],
        payments=data["payments"],
        deliveries=data["deliveries"],
        detection_timestamp=ts,
    )
    summary = summarize_reconciliation_issues(issues)
    written = write_reconciliation_reports(root, issues, summary, diagnostics)

    print(
        f"Reconciliation complete: {summary['total_issue_instances']} issue instances across "
        f"{summary['distinct_affected_orders']} distinct orders "
        f"(+ {summary['distinct_orphan_payments']} orphan payment) | "
        f"breakdown={summary['counts_by_issue_type']}"
    )
    return {
        "issues": issues,
        "summary": summary,
        "diagnostics": diagnostics,
        "written_files": {k: str(v) for k, v in written.items()},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Execute ShopSphere order reconciliation engine.")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    args = parser.parse_args()
    run_reconciliation(args.root.resolve())
