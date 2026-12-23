"""Tests for Member 5 business analytics exports, Star Schema BI views, DAX parity, and PBIP files."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from src.analytics.run_reports import run_business_analytics
from src.analytics.validate_bi_model import validate_bi_reporting_views

ROOT = Path(__file__).resolve().parents[1]


def test_business_analytics_generates_all_reports():
    res = run_business_analytics(ROOT)
    out_dir = ROOT / "reports" / "business"

    required_csvs = [
        "sales_summary.csv",
        "revenue_by_month.csv",
        "daily_revenue.csv",
        "sales_by_source.csv",
        "sales_by_category.csv",
        "top_products.csv",
        "top_customers.csv",
        "city_wise_sales.csv",
        "payment_summary.csv",
        "failed_payments.csv",
        "order_status_summary.csv",
        "delivery_summary.csv",
        "repeat_customers.csv",
        "low_stock_high_sales.csv",
        "payment_mismatch_analysis.csv",
    ]
    for fname in required_csvs:
        p = out_dir / fname
        assert p.exists() and p.stat().st_size > 0, f"Missing or empty business report: {fname}"

    with (out_dir / "sales_summary.csv").open(encoding="utf-8") as f:
        s = list(csv.DictReader(f))[0]
    assert s["total_orders"] == "70"
    assert s["website_orders"] == "40"
    assert s["mobile_orders"] == "30"
    assert s["gross_order_value_inr"] == "706851.00"
    assert s["net_paid_revenue_inr"] == "719763.00"

    assert len(res["results"]["top_products.csv"]) == 10
    assert len(res["results"]["top_customers.csv"]) == 10
    assert len(res["results"]["repeat_customers.csv"]) == 24
    assert len(res["results"]["low_stock_high_sales.csv"]) == 4


def test_powerbi_star_schema_views_and_dax_parity():
    res = validate_bi_reporting_views(ROOT)
    assert res["view_counts"] == {
        "DimDate": 105,
        "DimCustomer": 26,
        "DimProduct": 13,
        "DimSource": 3,
        "DimOrderStatus": 9,
        "FactOrders": 70,
        "FactOrderItems": 70,
        "FactPayments": 69,
        "FactDeliveries": 69,
        "FactReconciliation": 30,
    }
    assert len(res["reconciliation_rows"]) >= 20
    assert all(r["status"] == "PASS" for r in res["reconciliation_rows"])


def test_powerbi_pbip_project_structure():
    pbi_dir = ROOT / "dashboard" / "powerbi"
    pbip = pbi_dir / "ShopSphere_Executive_Dashboard.pbip"
    sm_dir = pbi_dir / "ShopSphere_Executive_Dashboard.SemanticModel"
    rep_dir = pbi_dir / "ShopSphere_Executive_Dashboard.Report"

    assert pbip.exists()
    assert (pbi_dir / "DAX_Measures.md").exists()
    assert (pbi_dir / "power_query" / "ShopSphere_MySQL_Model.pq").exists()
    assert (sm_dir / "definition.pbism").exists()
    assert (sm_dir / "definition" / "relationships.tmdl").exists()
    assert (sm_dir / "definition" / "tables" / "_Measures.tmdl").exists()

    # Ensure zero hardcoded passwords in Power BI M / TMDL / docs
    pq_text = (pbi_dir / "power_query" / "ShopSphere_MySQL_Model.pq").read_text(encoding="utf-8")
    assert "127.0.0.1:3308" in pq_text and "ShopSphere_Ecommerce_DB" in pq_text
    assert "password=" not in pq_text.lower()

    # Validate 5 main pages + 1 drill-through page in report.json
    rep_json = json.loads((rep_dir / "report.json").read_text(encoding="utf-8"))
    sections = rep_json["sections"]
    assert len(sections) == 6
    names = [s["displayName"] for s in sections]
    assert names[:5] == [
        "1. Executive Overview",
        "2. Sales & Product Analytics",
        "3. Customer & Geo Analytics",
        "4. Payment & Delivery",
        "5. Reconciliation Control",
    ]
    assert "Drill-Through" in names[5]
