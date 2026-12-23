"""ShopSphere E-Commerce Data Integration Platform - End-to-End Pipeline Orchestrator (Steps 1-21)."""

from __future__ import annotations

import argparse
import csv
import logging
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from scripts.verify_starter_data import main as verify_starter_data
from src.analytics.run_reports import run_business_analytics
from src.analytics.validate_bi_model import validate_bi_reporting_views
from src.cleaning import read_csv_rows
from src.cleaning.generate_data_quality_report import run_cleaning_pipeline
from src.cleaning.validate_records import validate_cleaned_datasets
from src.database import new_batch_id
from src.database.connection import wait_for_mysql
from src.database.create_database import create_database
from src.database.create_tables import create_tables
from src.database.db_config import load_db_config
from src.database.load_customers import load_customers
from src.database.load_deliveries import load_deliveries
from src.database.load_order_items import load_order_items
from src.database.load_orders import load_orders
from src.database.load_payments import load_payments
from src.database.load_products import load_products
from src.database.validate_database import run_analytics_queries, validate_database
from src.integration.integrate_orders import integrate_all_orders
from src.integration.map_customers import main as run_map_customers
from src.integration.map_products import main as run_map_products
from src.integration.validate_mappings import validate_all_mappings
from src.profiling.generate_profile_report import generate_all_reports
from src.profiling.profile_datasets import verify_manifest
from src.reconciliation.reconcile_orders import run_reconciliation

TOTAL_STEPS = 21


def setup_logger(log_path: Path) -> logging.Logger:
    """Configure console and file logging for pipeline execution."""
    log_path.parent.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("shopsphere.pipeline")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()

    fmt = logging.Formatter("%(asctime)s | %(levelname)-7s | %(message)s", "%Y-%m-%d %H:%M:%S")
    fh = logging.FileHandler(log_path, encoding="utf-8")
    fh.setFormatter(fmt)
    sh = logging.StreamHandler(sys.stdout)
    sh.setFormatter(fmt)
    logger.addHandler(fh)
    logger.addHandler(sh)
    return logger


def ensure_mysql_running(root: Path, logger: logging.Logger) -> None:
    """Verify MySQL is reachable; start via docker compose if needed."""
    cfg = load_db_config(root=root)
    use_root = bool(cfg.root_password)
    try:
        wait_for_mysql(cfg, timeout_seconds=5, as_root=use_root, root=root)
        logger.info("MySQL 8.0 reachable at %s:%s", cfg.host, cfg.port)
        return
    except TimeoutError:
        logger.info("MySQL not responding yet at %s:%s; running 'docker compose up -d'...", cfg.host, cfg.port)

    proc = subprocess.run(
        ["docker", "compose", "up", "-d"],
        cwd=root,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"Failed to start MySQL container: {proc.stderr.strip() or proc.stdout.strip()}")
    wait_for_mysql(cfg, timeout_seconds=90, as_root=use_root, root=root)
    logger.info("MySQL 8.0 started and healthy at %s:%s", cfg.host, cfg.port)


def run_pipeline(root: Path = ROOT_DIR) -> dict:
    """Execute all 21 ShopSphere pipeline stages sequentially; fail fast on any error."""
    log_path = root / "logs" / "pipeline_run.log"
    logger = setup_logger(log_path)
    started = datetime.now(timezone.utc)
    step_records: list[dict[str, str]] = []
    state: dict = {"db_load": []}

    def execute_step(step_no: int, title: str, fn):
        t0 = time.monotonic()
        logger.info("STEP %02d/%02d START | %s", step_no, TOTAL_STEPS, title)
        try:
            res = fn()
            elapsed = round(time.monotonic() - t0, 3)
            step_records.append(
                {"step": f"{step_no:02d}", "title": title, "status": "PASS", "duration_sec": str(elapsed)}
            )
            logger.info("STEP %02d/%02d PASS  | %s (%.3fs)", step_no, TOTAL_STEPS, title, elapsed)
            return res
        except Exception as exc:
            elapsed = round(time.monotonic() - t0, 3)
            step_records.append(
                {"step": f"{step_no:02d}", "title": title, "status": f"FAIL: {exc}", "duration_sec": str(elapsed)}
            )
            logger.exception("STEP %02d/%02d FAIL  | %s: %s", step_no, TOTAL_STEPS, title, exc)
            raise

    # STEP 01: Verify raw datasets
    def step_01():
        verify_starter_data()
        manifest = verify_manifest(root)
        assert all(v["sha256_match"] and v["rows_match"] for v in manifest.values()), "Manifest integrity failed"
        return manifest

    execute_step(1, "Verify raw datasets and MANIFEST checksums", step_01)

    # STEP 02: Run profiling
    state["profiling"] = execute_step(2, "Execute Member 1 source data profiling", lambda: generate_all_reports(root))

    # STEP 03: Run customer mapping
    state["customer_mapping"] = execute_step(3, "Execute Member 2 customer mapping", lambda: run_map_customers(root))

    # STEP 04: Run product mapping
    state["product_mapping"] = execute_step(4, "Execute Member 2 product mapping", lambda: run_map_products(root))
    state["mappings"] = {
        "customers_mapped": len(state["customer_mapping"]),
        "products_mapped": len(state["product_mapping"]),
    }

    # STEP 05: Integrate website and mobile orders
    def step_05():
        integ = integrate_all_orders(root)
        val = validate_all_mappings(root)
        return {"integration": integ, "validation": val}

    state["integration"] = execute_step(5, "Integrate website and mobile orders", step_05)

    # STEP 06: Clean and transform
    state["cleaning"] = execute_step(6, "Clean and transform all six datasets", lambda: run_cleaning_pipeline(root))

    # STEP 07: Validate & verify data quality reports
    def step_07():
        clean_dir = root / "data" / "cleaned"
        findings, counts = validate_cleaned_datasets(
            orders=read_csv_rows(clean_dir / "orders_clean.csv"),
            order_items=read_csv_rows(clean_dir / "order_items_clean.csv"),
            customers=read_csv_rows(clean_dir / "customers_clean.csv"),
            products=read_csv_rows(clean_dir / "products_clean.csv"),
            payments=read_csv_rows(clean_dir / "payments_clean.csv"),
            deliveries=read_csv_rows(clean_dir / "deliveries_clean.csv"),
        )
        assert counts["ORDER_WITHOUT_PAYMENT"] == 2
        assert counts["PAYMENT_WITHOUT_ORDER"] == 1
        assert counts["ORDER_WITHOUT_DELIVERY"] == 2
        assert counts["DELIVERY_WITHOUT_ORDER"] == 1
        for req in ("cleaning_summary.csv", "data_quality_report.csv", "data_quality_report.md", "rejected_records.csv"):
            assert (root / "reports" / "data_quality" / req).exists(), f"Missing data quality report: {req}"
        return {"findings": len(findings), "counts": dict(counts)}

    state["cleaned_validation"] = execute_step(7, "Generate and verify data quality reports", step_07)

    # STEP 08: Start/check MySQL
    execute_step(8, "Start/check MySQL 8.0 service", lambda: ensure_mysql_running(root, logger))

    # STEP 09: Create or validate schema
    def step_09():
        create_database(root)
        create_tables(root)
        return True

    execute_step(9, "Create or validate ShopSphere_Ecommerce_DB schema", step_09)

    cfg = load_db_config(root=root)
    batch_id = new_batch_id("shopsphere")

    # STEP 10-15: Parent-before-child idempotent MySQL loads
    for step_idx, label, loader in (
        (10, "Load Customers idempotently", load_customers),
        (11, "Load Products idempotently", load_products),
        (12, "Load Orders idempotently", load_orders),
        (13, "Load Order_Items idempotently", load_order_items),
        (14, "Load Payments idempotently", load_payments),
        (15, "Load Deliveries idempotently", load_deliveries),
    ):
        res = execute_step(step_idx, label, lambda fn=loader: fn(root=root, config=cfg, batch_id=batch_id))
        state["db_load"].append(res)

    # Write last_load_summary.csv
    load_audit_path = root / "reports" / "database" / "last_load_summary.csv"
    load_audit_path.parent.mkdir(parents=True, exist_ok=True)
    with load_audit_path.open("w", encoding="utf-8", newline="") as handle:
        fields = [
            "batch_id",
            "table_name",
            "source_file",
            "rows_staged",
            "rows_inserted",
            "rows_updated",
            "rows_unchanged",
            "status",
        ]
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(state["db_load"])

    # STEP 16: Run database validation & core KPIs
    def step_16():
        val = validate_database(root)
        analytics = run_analytics_queries(root)
        assert len(analytics) == 16
        out_csv = root / "reports" / "database" / "core_analytics_summary.csv"
        with out_csv.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=["query_number", "row_count", "first_row_preview"], lineterminator="\n")
            writer.writeheader()
            for q in analytics:
                preview = str(q["rows"][0]) if q["rows"] else ""
                writer.writerow({"query_number": q["query_number"], "row_count": q["row_count"], "first_row_preview": preview})
        return val

    state["db_validation"] = execute_step(16, "Run database validation and 16 core SQL checks", step_16)

    # STEP 17: Execute business analytics
    state["analytics"] = execute_step(17, "Execute Member 5 business analytics SQL and exports", lambda: run_business_analytics(root))

    # STEP 18: Execute reconciliation
    state["reconciliation"] = execute_step(18, "Execute Member 5 order reconciliation engine", lambda: run_reconciliation(root))

    # STEP 19: Verify all generated business and reconciliation CSV reports
    def step_19():
        biz_dir = root / "reports" / "business"
        rec_dir = root / "reports" / "reconciliation"
        expected_biz = [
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
        expected_rec = [
            "reconciliation_summary.csv",
            "reconciliation_details.csv",
            "missing_payments.csv",
            "orphan_payments.csv",
            "payment_mismatches.csv",
            "cancelled_successful_payments.csv",
            "paid_without_delivery.csv",
            "cancelled_delivered.csv",
        ]
        for fname in expected_biz:
            p = biz_dir / fname
            assert p.exists() and p.stat().st_size > 0, f"Missing or empty business CSV: {p}"
        for fname in expected_rec:
            p = rec_dir / fname
            assert p.exists() and p.stat().st_size > 0, f"Missing or empty reconciliation CSV: {p}"
        return {"business_csvs": len(expected_biz), "reconciliation_csvs": len(expected_rec)}

    state["csv_verification"] = execute_step(19, "Verify generated business and reconciliation CSV reports", step_19)

    # STEP 20: Generate final execution summary
    def step_20():
        finished = datetime.now(timezone.utc)
        summary_md = [
            "# ShopSphere End-to-End Pipeline Execution Summary",
            "",
            f"- **Executed (UTC):** {started.strftime('%Y-%m-%d %H:%M:%S')} -> {finished.strftime('%Y-%m-%d %H:%M:%S')}",
            f"- **Target MySQL Endpoint:** `{cfg.host}:{cfg.port}` -> `{cfg.database}`",
            f"- **Total Stages Verified:** `{TOTAL_STEPS}/{TOTAL_STEPS}`",
            "",
            "## Pipeline Stage Results",
            "| Step | Stage | Status | Duration (s) |",
            "|---|---|---|---:|",
        ]
        for s in step_records:
            summary_md.append(f"| {s['step']} | {s['title']} | **{s['status']}** | {s['duration_sec']} |")
        summary_md.append("| 20 | Generate final pipeline execution summary | **PASS** | <0.01 |")
        summary_md.append("| 21 | Validate Power BI Star Schema reporting views | **NEXT** | - |")

        summary_md.extend(
            [
                "",
                "## Database Load Summary (Latest Batch)",
                "| Table | Staged | Inserted | Updated | Unchanged | Status |",
                "|---|---:|---:|---:|---:|---|",
            ]
        )
        for item in state["db_load"]:
            summary_md.append(
                f"| `{item['table_name']}` | {item['rows_staged']} | {item['rows_inserted']} | "
                f"{item['rows_updated']} | {item['rows_unchanged']} | {item['status']} |"
            )

        summary_md.extend(
            [
                "",
                "## Database Row Counts Verified",
                "| Table | Verified Rows |",
                "|---|---:|",
            ]
        )
        for tbl, cnt in state["db_validation"]["counts"].items():
            summary_md.append(f"| `{tbl}` | {cnt} |")

        recon_sum = state["reconciliation"]["summary"]
        summary_md.extend(
            [
                "",
                "## Member 5 Reconciliation Summary",
                f"- **Total Issue Instances:** `{recon_sum['total_issue_instances']}`",
                f"- **Distinct Affected Orders:** `{recon_sum['distinct_affected_orders']}` (+ `{recon_sum['distinct_orphan_payments']}` orphan payment)",
                "",
                "| Issue Type | Count |",
                "|---|---:|",
            ]
        )
        for k, v in recon_sum["counts_by_issue_type"].items():
            summary_md.append(f"| `{k}` | {v} |")

        reports_dir = root / "reports"
        (reports_dir / "pipeline_execution_summary.md").write_text("\n".join(summary_md) + "\n", encoding="utf-8")
        return True

    execute_step(20, "Generate final pipeline execution summary", step_20)

    # STEP 21: Validate Power BI reporting views and append BI verification section
    state["bi_validation"] = execute_step(
        21,
        "Validate Power BI Star Schema reporting views and SQL-DAX parity",
        lambda: validate_bi_reporting_views(root),
    )
    summary_path = root / "reports" / "pipeline_execution_summary.md"
    bi_lines = [
        "",
        "## Power BI Reporting Views & SQL-DAX Parity (Step 21 PASS)",
        "| Star Schema View | Verified Rows |",
        "|---|---:|",
    ] + [f"| `{vn}` | {vc} |" for vn, vc in state["bi_validation"]["view_counts"].items()]
    updated_summary = summary_path.read_text(encoding="utf-8").replace(
        "| 21 | Validate Power BI Star Schema reporting views | **NEXT** | - |",
        f"| 21 | Validate Power BI Star Schema reporting views and SQL-DAX parity | **PASS** | {step_records[-1]['duration_sec']} |",
    ) + "\n".join(bi_lines) + "\n"
    summary_path.write_text(updated_summary, encoding="utf-8")
    logger.info("FULL SHOPSPHERE PIPELINE COMPLETED SUCCESSFULLY (%d/%d steps PASS)", TOTAL_STEPS, TOTAL_STEPS)
    return state


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Execute the complete ShopSphere Data Integration Pipeline.")
    parser.add_argument("--root", type=Path, default=ROOT_DIR)
    args = parser.parse_args()
    run_pipeline(args.root.resolve())
