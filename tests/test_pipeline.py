"""End-to-end tests for run_pipeline.py full 21-step execution and idempotency."""

from __future__ import annotations

from pathlib import Path

from run_pipeline import run_pipeline

ROOT = Path(__file__).resolve().parents[1]


def test_full_pipeline_execution_and_idempotency():
    first = run_pipeline(ROOT)
    assert first["db_validation"]["counts"] == {
        "Customers": 25,
        "Products": 12,
        "Orders": 70,
        "Order_Items": 70,
        "Payments": 69,
        "Deliveries": 69,
    }
    assert first["reconciliation"]["summary"]["total_issue_instances"] == 30
    assert first["reconciliation"]["summary"]["distinct_affected_orders"] == 17
    assert first["bi_validation"]["view_counts"]["FactOrders"] == 70
    assert first["bi_validation"]["view_counts"]["FactReconciliation"] == 30

    second = run_pipeline(ROOT)
    for item in second["db_load"]:
        assert item["rows_inserted"] == 0, f"Duplicate insert detected on rerun for {item['table_name']}"
        assert item["rows_updated"] == 0, f"Unexpected update on rerun for {item['table_name']}"
        assert item["rows_unchanged"] == item["rows_staged"]

    assert (ROOT / "reports" / "pipeline_execution_summary.md").exists()
    assert (ROOT / "logs" / "pipeline_run.log").exists()
