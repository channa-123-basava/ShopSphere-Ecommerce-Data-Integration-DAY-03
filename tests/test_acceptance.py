"""Formal implementation of all 7 PDF Data Integration Acceptance Tests (Tests 1-7)."""

from __future__ import annotations

from pathlib import Path

from src.database import new_batch_id
from src.database.connection import get_connection, transaction
from src.database.db_config import load_db_config
from src.database.load_all_data import load_all_data
from src.database.load_customers import load_customers
from src.integration.map_customers import build_customer_matcher
from src.integration.map_products import build_product_matcher
from src.reconciliation.reconcile_orders import run_reconciliation
from src.reconciliation.reconciliation_rules import evaluate_all_reconciliation_rules

ROOT = Path(__file__).resolve().parents[1]


def test_case_01_customer_matching_no_false_merges():
    """TEST 1: Crosswalk resolves C026->C003; different customers sharing nothing or invalid mobile never merge."""
    cm = build_customer_matcher(ROOT)
    assert cm.resolve_website_customer("C026")[0] == "C003"
    assert cm.resolve_mobile_customer("+91 98765 10003")[0] == "C003"
    assert cm.resolve_mobile_customer("98765-10009")[0] == "C009"
    # Unmatched mobile or customer ID must stay blank (never fuzzy-merged by name)
    assert cm.resolve_website_customer("C999")[0] == ""
    assert cm.resolve_mobile_customer("9999999999")[0] == ""


def test_case_02_product_mapping():
    """TEST 2: Website PROD101 and mobile ITEM501 map to single canonical product PROD101."""
    pm = build_product_matcher(ROOT)
    assert pm.resolve_website_product("PROD101")[0] == "PROD101"
    assert pm.resolve_mobile_item("ITEM501")[0] == "PROD101"
    assert pm.resolve_website_product("PROD999")[0] == ""
    assert pm.resolve_mobile_item("ITEM999")[0] == ""


def test_case_03_duplicate_order_prevention_on_reloads():
    """TEST 3: Re-running database loads causes 0 inserts, 0 updates, and retains exactly 70 orders."""
    res1 = load_all_data(ROOT, ensure_schema=False)
    res2 = load_all_data(ROOT, ensure_schema=False)
    for item in res2:
        assert item["rows_inserted"] == 0
        assert item["rows_updated"] == 0
        assert item["rows_unchanged"] == item["rows_staged"]

    cfg = load_db_config(ROOT)
    conn = get_connection(cfg, use_database=True, root=ROOT)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS cnt FROM Orders")
            assert cur.fetchone()["cnt"] == 70
    finally:
        conn.close()


def test_case_04_payment_mismatch_5000_vs_4500_and_live_evidence():
    """TEST 4: INR 5,000 order vs INR 4,500 payment flags INR 500 difference; live WEB1008 & MOB2008 verified."""
    issues, _ = evaluate_all_reconciliation_rules(
        orders=[{"order_id": "SYN-5000", "source_system": "website", "source_order_id": "SYN", "order_status": "confirmed", "total_amount": "5000.00"}],
        order_items=[{"order_id": "SYN-5000", "quantity": 2, "unit_price": "2500.00"}],
        payments=[{"payment_id": "PAY-SYN", "order_id": "SYN-5000", "order_reference_raw": "SYN", "payment_amount": "4500.00", "payment_status": "successful"}],
        deliveries=[{"delivery_id": "DEL-SYN", "order_id": "SYN-5000", "delivery_status": "delivered"}],
        detection_timestamp="2026-12-23 00:00:00",
    )
    mism = [r for r in issues if r["issue_type"] == "PAYMENT_AMOUNT_MISMATCH"]
    assert len(mism) == 1 and mism[0]["difference_amount"] == "500.00"

    live = run_reconciliation(ROOT)
    live_mism = {r["order_id"]: r for r in live["issues"] if r["issue_type"] == "PAYMENT_AMOUNT_MISMATCH"}
    assert live_mism["WEB-WEB1008"]["difference_amount"] == "500.00"
    assert live_mism["MOB-MOB2008"]["difference_amount"] == "200.00"


def test_case_05_paid_order_missing_delivery():
    """TEST 5: Successful payment with missing delivery record is detected."""
    live = run_reconciliation(ROOT)
    paid_no_delv = [r for r in live["issues"] if r["issue_type"] == "PAID_WITHOUT_DELIVERY"]
    assert len(paid_no_delv) == 1
    assert paid_no_delv[0]["order_id"] == "WEB-WEB1016"


def test_case_06_cancelled_order_successful_payment():
    """TEST 6: Cancelled order with successful payment is detected."""
    live = run_reconciliation(ROOT)
    canc_paid = {r["order_id"] for r in live["issues"] if r["issue_type"] == "CANCELLED_WITH_SUCCESSFUL_PAYMENT"}
    assert len(canc_paid) == 12
    assert "WEB-WEB1015" in canc_paid


def test_case_07_incremental_hourly_loading_processes_only_new_or_changed():
    """TEST 7: Incremental load via SHA-256 record_hash updates only changed records and leaves others untouched."""
    cfg = load_db_config(ROOT)
    conn = get_connection(cfg, use_database=True, root=ROOT)
    try:
        with transaction(conn) as cur:
            cur.execute("UPDATE Customers SET city = 'OldHourlyCity', record_hash = REPEAT('1', 64) WHERE customer_id = 'C002'")
    finally:
        conn.close()

    res = load_customers(ROOT, config=cfg, batch_id=new_batch_id("hourly_inc"))
    assert res["rows_updated"] == 1
    assert res["rows_inserted"] == 0
    assert res["rows_unchanged"] == 24
