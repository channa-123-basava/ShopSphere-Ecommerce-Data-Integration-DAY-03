"""Unit, integration, and SQL-parity tests for Member 5 Order Reconciliation Engine."""

from __future__ import annotations

import csv
from pathlib import Path

from src.database.connection import get_connection, split_sql_statements
from src.database.db_config import load_db_config
from src.reconciliation.reconcile_orders import run_reconciliation
from src.reconciliation.reconciliation_rules import (
    evaluate_all_reconciliation_rules,
    summarize_reconciliation_issues,
)

ROOT = Path(__file__).resolve().parents[1]


def test_reconciliation_rules_unit_scenarios():
    """Verify all 6 reconciliation scenarios, tolerance, NULL-amount exclusion, and overlap handling."""
    orders = [
        {"order_id": "O-MISS", "source_system": "website", "source_order_id": "1", "order_status": "placed", "total_amount": "1000.00"},
        {"order_id": "O-FAIL", "source_system": "mobile", "source_order_id": "2", "order_status": "processing", "total_amount": "1000.00"},
        {"order_id": "O-MISM", "source_system": "website", "source_order_id": "3", "order_status": "confirmed", "total_amount": "5000.00"},
        {"order_id": "O-TOL", "source_system": "website", "source_order_id": "4", "order_status": "confirmed", "total_amount": "500.00"},
        {"order_id": "O-CANC", "source_system": "mobile", "source_order_id": "5", "order_status": "cancelled", "total_amount": "2000.00"},
        {"order_id": "O-NODEL", "source_system": "website", "source_order_id": "6", "order_status": "delivered", "total_amount": "1500.00"},
        {"order_id": "O-UNK", "source_system": "website", "source_order_id": "7", "order_status": "confirmed", "total_amount": ""},
    ]
    items = [
        {"order_id": "O-MISS", "quantity": 1, "unit_price": "1000.00"},
        {"order_id": "O-FAIL", "quantity": 1, "unit_price": "1000.00"},
        {"order_id": "O-MISM", "quantity": 2, "unit_price": "2500.00"},
        {"order_id": "O-TOL", "quantity": 1, "unit_price": "500.00"},
        {"order_id": "O-CANC", "quantity": 2, "unit_price": "1000.00"},
        {"order_id": "O-NODEL", "quantity": 1, "unit_price": "1500.00"},
        {"order_id": "O-UNK", "quantity": 1, "unit_price": ""},
    ]
    payments = [
        # O-MISS intentionally absent
        {"payment_id": "P-FAIL", "order_id": "O-FAIL", "order_reference_raw": "2", "payment_amount": "0.00", "payment_status": "failed"},
        {"payment_id": "P-MISM", "order_id": "O-MISM", "order_reference_raw": "3", "payment_amount": "4500.00", "payment_status": "successful"},
        {"payment_id": "P-TOL", "order_id": "O-TOL", "order_reference_raw": "4", "payment_amount": "499.99", "payment_status": "successful"},
        {"payment_id": "P-CANC", "order_id": "O-CANC", "order_reference_raw": "5", "payment_amount": "2000.00", "payment_status": "successful"},
        {"payment_id": "P-NODEL", "order_id": "O-NODEL", "order_reference_raw": "6", "payment_amount": "1500.00", "payment_status": "successful"},
        {"payment_id": "P-UNK", "order_id": "O-UNK", "order_reference_raw": "7", "payment_amount": "999.00", "payment_status": "successful"},
        {"payment_id": "P-ORPH", "order_id": "", "order_reference_raw": "WEB9999", "payment_amount": "777.00", "payment_status": "successful"},
    ]
    deliveries = [
        {"delivery_id": "D-MISS", "order_id": "O-MISS", "delivery_status": "pending"},
        {"delivery_id": "D-FAIL", "order_id": "O-FAIL", "delivery_status": "in_transit"},
        {"delivery_id": "D-MISM", "order_id": "O-MISM", "delivery_status": "delivered"},
        {"delivery_id": "D-TOL", "order_id": "O-TOL", "delivery_status": "delivered"},
        {"delivery_id": "D-CANC", "order_id": "O-CANC", "delivery_status": "delivered"},
        # O-NODEL has no delivery
        {"delivery_id": "D-UNK", "order_id": "O-UNK", "delivery_status": "delivered"},
    ]

    issues, diag = evaluate_all_reconciliation_rules(
        orders=orders,
        order_items=items,
        payments=payments,
        deliveries=deliveries,
        detection_timestamp="2026-12-23 00:00:00",
    )
    summary = summarize_reconciliation_issues(issues)
    by_pair = {(r["order_id"], r["issue_type"]): r for r in issues}

    # Scenario 1: only O-MISS is missing payment (not O-FAIL)
    assert ("O-MISS", "ORDER_WITHOUT_PAYMENT") in by_pair
    assert ("O-FAIL", "ORDER_WITHOUT_PAYMENT") not in by_pair
    assert diag["payment_coverage_breakdown"]["failed"] == 1

    # Scenario 2: P-ORPH
    assert ("", "PAYMENT_WITHOUT_ORDER") in by_pair

    # Scenario 3: O-MISM flagged (500.00); O-TOL within 0.01 tolerance NOT flagged; O-UNK unknown expected NOT flagged
    assert by_pair[("O-MISM", "PAYMENT_AMOUNT_MISMATCH")]["difference_amount"] == "500.00"
    assert ("O-TOL", "PAYMENT_AMOUNT_MISMATCH") not in by_pair
    assert ("O-UNK", "PAYMENT_AMOUNT_MISMATCH") not in by_pair

    # Scenarios 4, 5, 6
    assert ("O-CANC", "CANCELLED_WITH_SUCCESSFUL_PAYMENT") in by_pair
    assert ("O-NODEL", "PAID_WITHOUT_DELIVERY") in by_pair
    assert ("O-CANC", "CANCELLED_ORDER_MARKED_DELIVERED") in by_pair

    # Overlap accounting: O-CANC appears twice, P-ORPH has blank order_id
    assert summary["total_issue_instances"] == 6
    assert summary["distinct_affected_orders"] == 4


def test_live_reconciliation_outputs_and_sql_parity():
    """Run reconciliation against live MySQL, verify all 8 CSVs, determinism, and SQL parity."""
    res1 = run_reconciliation(ROOT, detection_timestamp="2026-12-23 12:00:00")
    details_path = ROOT / "reports" / "reconciliation" / "reconciliation_details.csv"
    first_bytes = details_path.read_bytes()

    res2 = run_reconciliation(ROOT, detection_timestamp="2026-12-23 12:00:00")
    second_bytes = details_path.read_bytes()
    assert first_bytes == second_bytes, "Reconciliation output must be deterministic"

    s = res1["summary"]
    assert s["total_issue_instances"] == 30
    assert s["distinct_affected_orders"] == 17
    assert s["distinct_orphan_payments"] == 1
    assert s["counts_by_issue_type"] == {
        "ORDER_WITHOUT_PAYMENT": 2,
        "PAYMENT_WITHOUT_ORDER": 1,
        "PAYMENT_AMOUNT_MISMATCH": 2,
        "CANCELLED_WITH_SUCCESSFUL_PAYMENT": 12,
        "PAID_WITHOUT_DELIVERY": 1,
        "CANCELLED_ORDER_MARKED_DELIVERED": 12,
    }

    expected_csvs = [
        "reconciliation_summary.csv",
        "reconciliation_details.csv",
        "missing_payments.csv",
        "orphan_payments.csv",
        "payment_mismatches.csv",
        "cancelled_successful_payments.csv",
        "paid_without_delivery.csv",
        "cancelled_delivered.csv",
    ]
    for fname in expected_csvs:
        p = ROOT / "reports" / "reconciliation" / fname
        assert p.exists() and p.stat().st_size > 0, f"Missing reconciliation CSV: {fname}"

    # Verify known mismatch rows
    with (ROOT / "reports" / "reconciliation" / "payment_mismatches.csv").open(encoding="utf-8") as f:
        mismatches = {r["order_id"]: r for r in csv.DictReader(f)}
    assert mismatches["WEB-WEB1008"]["difference_amount"] == "500.00"
    assert mismatches["MOB-MOB2008"]["difference_amount"] == "200.00"

    # Verify SQL script sql/reconciliation/reconciliation_checks.sql returns identical scenario counts
    cfg = load_db_config(ROOT)
    sql_text = (ROOT / "sql" / "reconciliation" / "reconciliation_checks.sql").read_text(encoding="utf-8")
    stmts = [st for st in split_sql_statements(sql_text) if not st.strip().upper().startswith("USE ")]
    assert len(stmts) == 7  # 1 coverage diagnostic + 6 scenario queries
    conn = get_connection(cfg, use_database=True, root=ROOT)
    try:
        with conn.cursor() as cur:
            sql_counts = []
            for st in stmts[1:]:
                cur.execute(st)
                sql_counts.append(len(cur.fetchall()))
    finally:
        conn.close()
    assert sql_counts == [2, 1, 2, 12, 1, 12]
