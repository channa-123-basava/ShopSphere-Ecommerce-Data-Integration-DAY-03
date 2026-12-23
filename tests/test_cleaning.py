"""Comprehensive unit and integration tests for Member 3 cleaning & validation."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

from src.cleaning import (
    deduplicate_by_key,
    load_city_map,
    parse_decimal_money,
    parse_integer,
    standardize_city,
    standardize_date,
    standardize_email,
    standardize_mobile,
    standardize_status,
)
from src.cleaning.calculate_order_amounts import (
    calculate_line_amount,
    compute_order_totals,
    evaluate_payment_discrepancy,
)
from src.cleaning.generate_data_quality_report import run_cleaning_pipeline

ROOT = Path(__file__).resolve().parents[1]


def test_standardization_functions():
    assert standardize_mobile("+91 98765 10003") == "9876510003"
    assert standardize_mobile("98765-10009") == "9876510009"
    assert standardize_mobile("999") == ""

    assert standardize_email("  ISHAAN.PATEL@EXAMPLE.COM ") == "ishaan.patel@example.com"
    assert standardize_email("not-an-email") == ""
    assert standardize_email("") == ""

    city_map = load_city_map(ROOT)
    assert standardize_city("BANGALORE ", city_map) == ("Bengaluru", True)
    assert standardize_city("Hydrabad", city_map) == ("Hyderabad", True)
    assert standardize_city("", city_map) == ("", False)

    assert standardize_date("07/01/2026") == "2026-01-07"
    assert standardize_date("09-Jan-2026") == "2026-01-09"
    assert standardize_date("11-01-2026") == "2026-01-11"
    assert standardize_date("2026-01-13") == "2026-01-13"
    assert standardize_date("bad-date") == ""

    assert standardize_status("IN TRANSIT", "order") == "shipped"
    assert standardize_status("In Transit", "delivery") == "in_transit"
    assert standardize_status("SUCCESS", "payment") == "successful"
    assert standardize_status("Canceled", "order") == "cancelled"


def test_numeric_rejection_and_amounts():
    assert parse_integer("3", positive_only=True) == "3"
    assert parse_integer("0", positive_only=True) == ""
    assert parse_integer("0", positive_only=False) == "0"
    assert parse_integer("-2", positive_only=False) == ""
    assert parse_integer("N/A", positive_only=False) == ""

    assert parse_decimal_money("2999.00") == "2999.00"
    assert parse_decimal_money("-50.00") == ""
    assert parse_decimal_money("N/A") == ""
    assert parse_decimal_money("NaN") == ""

    assert calculate_line_amount("2", "2999.00") == "5998.00"
    assert calculate_line_amount("2", "") == ""
    assert calculate_line_amount("-1", "100.00") == ""

    totals = compute_order_totals(
        [
            {"order_id": "O1", "line_amount": "100.00"},
            {"order_id": "O1", "line_amount": "50.50"},
            {"order_id": "O2", "line_amount": ""},
        ]
    )
    assert totals == {"O1": "150.50", "O2": ""}

    pay_sum, diff, mismatch = evaluate_payment_discrepancy("11997.00", ["11497.00"])
    assert (pay_sum, diff, mismatch) == ("11497.00", "500.00", True)
    assert evaluate_payment_discrepancy("100.00", ["100.00"]) == ("100.00", "0.00", False)
    assert evaluate_payment_discrepancy("100.00", []) == ("", "", False)


def test_deduplication_exact_vs_conflicting():
    rows = [
        {"id": "K1", "val": "10"},
        {"id": "K1", "val": "10"},
        {"id": "K2", "val": "20"},
        {"id": "K2", "val": "30"},
    ]
    accepted, q = deduplicate_by_key(rows, lambda r: r["id"], "test.csv")
    assert len(accepted) == 1 and accepted[0][1]["id"] == "K1"
    reasons = [item["rejection_reason"] for item in q]
    assert reasons.count("EXACT_DUPLICATE") == 1
    assert reasons.count("CONFLICTING_DUPLICATE_KEY") == 2


def test_full_cleaning_pipeline_outputs():
    res = run_cleaning_pipeline(ROOT)
    assert len(res["customers"]) == 25
    assert len(res["products"]) == 12
    assert len(res["orders"]) == 70
    assert len(res["order_items"]) == 70
    assert len(res["payments"]) == 69
    assert len(res["deliveries"]) == 69

    # Verify expected quarantined / nullified test cases
    orders_by_id = {r["order_id"]: r for r in res["orders"]}
    items_by_oid = {r["order_id"]: r for r in res["order_items"]}
    pays_by_id = {r["payment_id"]: r for r in res["payments"]}
    delv_by_id = {r["delivery_id"]: r for r in res["deliveries"]}

    assert orders_by_id["WEB-WEB1011"]["customer_id"] == ""
    assert orders_by_id["MOB-MOB2011"]["customer_id"] == ""
    assert items_by_oid["WEB-WEB1012"]["product_id"] == ""
    assert items_by_oid["MOB-MOB2012"]["product_id"] == ""
    assert items_by_oid["WEB-WEB1022"]["unit_price"] == ""
    assert items_by_oid["WEB-WEB1022"]["line_amount"] == ""
    assert orders_by_id["WEB-WEB1022"]["total_amount"] == ""
    assert items_by_oid["MOB-MOB2019"]["unit_price"] == ""
    assert pays_by_id["PAY0053"]["payment_amount"] == ""
    assert pays_by_id["PAY9999"]["order_id"] == ""
    assert delv_by_id["DEL0056"]["delivery_date"] == ""
    assert delv_by_id["DEL9999"]["order_id"] == ""

    ic = res["issue_counts"]
    assert ic["PAYMENT_AMOUNT_MISMATCH"] == 2
    assert ic["ORDER_WITHOUT_PAYMENT"] == 2
    assert ic["PAYMENT_WITHOUT_ORDER"] == 1
    assert ic["ORDER_WITHOUT_DELIVERY"] == 2
    assert ic["DELIVERY_WITHOUT_ORDER"] == 1

    # Verify all required CSV outputs exist
    for p in (
        ROOT / "data/cleaned/customers_clean.csv",
        ROOT / "data/cleaned/products_clean.csv",
        ROOT / "data/cleaned/orders_clean.csv",
        ROOT / "data/cleaned/order_items_clean.csv",
        ROOT / "data/cleaned/payments_clean.csv",
        ROOT / "data/cleaned/deliveries_clean.csv",
        ROOT / "data/quarantine/rejected_records.csv",
        ROOT / "reports/data_quality/cleaning_summary.csv",
        ROOT / "reports/data_quality/rejected_records.csv",
        ROOT / "reports/data_quality/data_quality_report.csv",
    ):
        assert p.exists(), f"Missing output file {p}"
