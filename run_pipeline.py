"""ShopSphere E-Commerce Data Integration Platform - End-to-End Pipeline Orchestrator (Steps 1-13)."""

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
from src.cleaning import read_csv_rows
from src.cleaning.generate_data_quality_report import run_cleaning_pipeline
from src.cleaning.validate_records import validate_cleaned_datasets
from src.database.connection import wait_for_mysql
from src.database.create_database import create_database
from src.database.create_tables import create_tables
from src.database.db_config import load_db_config
from src.database.load_all_data import load_all_data
from src.database.validate_database import run_analytics_queries, validate_database
from src.integration.integrate_orders import integrate_all_orders
from src.integration.map_customers import main as run_map_customers
from src.integration.map_products import main as run_map_products
from src.integration.validate_mappings import validate_all_mappings
from src.profiling.generate_profile_report import generate_all_reports
from src.profiling.profile_datasets import verify_manifest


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
    """Execute all 13 ShopSphere pipeline stages sequentially; fail fast on any error."""
    log_path = root / "logs" / "pipeline_run.log"
    logger = setup_logger(log_path)
    started = datetime.now(timezone.utc)
    step_records: list[dict[str, str]] = []
    state: dict = {}

    def execute_step(step_no: int, title: str, fn):
        t0 = time.monotonic()
        logger.info("STEP %02d/13 START | %s", step_no, title)
        try:
            res = fn()
            elapsed = round(time.monotonic() - t0, 3)
            step_records.append(
                {"step": f"{step_no:02d}", "title": title, "status": "PASS", "duration_sec": str(elapsed)}
            )
            logger.info("STEP %02d/13 PASS  | %s (%.3fs)", step_no, title, elapsed)
            return res
        except Exception as exc:
            elapsed = round(time.monotonic() - t0, 3)
            step_records.append(
                {"step": f"{step_no:02d}", "title": title, "status": f"FAIL: {exc}", "duration_sec": str(elapsed)}
            )
            logger.exception("STEP %02d/13 FAIL  | %s: %s", step_no, title, exc)
            raise

    # STEP 1: Verify source datasets
    def step_01():
        verify_starter_data()
        manifest = verify_manifest(root)
        assert all(v["sha256_match"] and v["rows_match"] for v in manifest.values()), "Manifest integrity failed"
        return manifest

    execute_step(1, "Verify source datasets and MANIFEST checksums", step_01)

    # STEP 2: Execute Member 1 profiling
    state["profiling"] = execute_step(2, "Execute Member 1 source data profiling", lambda: generate_all_reports(root))

    # STEP 3: Execute Member 2 customer and product mapping
    def step_03():
        cust_map = run_map_customers(root)
        prod_map = run_map_products(root)
        return {"customers_mapped": len(cust_map), "products_mapped": len(prod_map)}

    state["mappings"] = execute_step(3, "Execute Member 2 customer and product mapping", step_03)

    # STEP 4: Integrate website and mobile orders
    def step_04():
        integ = integrate_all_orders(root)
        val = validate_all_mappings(root)
        return {"integration": integ, "validation": val}

    state["integration"] = execute_step(4, "Integrate website and mobile orders", step_04)

    # STEP 5: Execute Member 3 cleaning and transformation
    state["cleaning"] = execute_step(5, "Execute Member 3 cleaning and transformation", lambda: run_cleaning_pipeline(root))

    # STEP 6: Validate processed & cleaned datasets
    def step_06():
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
        return {"findings": len(findings), "counts": dict(counts)}

    state["cleaned_validation"] = execute_step(6, "Validate processed and cleaned datasets", step_06)

    # STEP 7: Start/check MySQL
    execute_step(7, "Start/check MySQL 8.0 service", lambda: ensure_mysql_running(root, logger))

    # STEP 8: Create ShopSphere_Ecommerce_DB
    execute_step(8, "Create ShopSphere_Ecommerce_DB and ShopSphere_Staging", lambda: create_database(root))

    # STEP 9: Create all six business tables
    execute_step(9, "Create all six core tables, staging tables, indexes, and constraints", lambda: create_tables(root))

    # STEP 10: Load all cleaned data into MySQL
    state["db_load"] = execute_step(10, "Load all cleaned datasets into MySQL idempotently", lambda: load_all_data(root, ensure_schema=False))

    # STEP 11: Run database validation
    state["db_validation"] = execute_step(11, "Run database integrity and relationship validation", lambda: validate_database(root))

    # STEP 12: Execute core SQL reports
    def step_12():
        analytics = run_analytics_queries(root)
        assert len(analytics) == 16
        out_csv = root / "reports" / "database" / "core_analytics_summary.csv"
        with out_csv.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=["query_number", "row_count", "first_row_preview"], lineterminator="\n")
            writer.writeheader()
            for q in analytics:
                preview = str(q["rows"][0]) if q["rows"] else ""
                writer.writerow({"query_number": q["query_number"], "row_count": q["row_count"], "first_row_preview": preview})
        return analytics

    state["analytics"] = execute_step(12, "Execute 16 core SQL analytics queries", step_12)

    # STEP 13: Generate final execution summary
    def step_13():
        cfg = load_db_config(root=root)
        finished = datetime.now(timezone.utc)
        summary_md = [
            "# ShopSphere End-to-End Pipeline Execution Summary",
            "",
            f"- **Executed (UTC):** {started.strftime('%Y-%m-%d %H:%M:%S')} -> {finished.strftime('%Y-%m-%d %H:%M:%S')}",
            f"- **Target MySQL Endpoint:** `{cfg.host}:{cfg.port}` -> `{cfg.database}`",
            "",
            "## Pipeline Stage Results",
            "| Step | Stage | Status | Duration (s) |",
            "|---|---|---|---:|",
        ]
        for s in step_records:
            summary_md.append(f"| {s['step']} | {s['title']} | **{s['status']}** | {s['duration_sec']} |")
        summary_md.append("| 13 | Generate final pipeline execution summary | **PASS** | <0.01 |")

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

        reports_dir = root / "reports"
        (reports_dir / "pipeline_execution_summary.md").write_text("\n".join(summary_md) + "\n", encoding="utf-8")
        return True

    execute_step(13, "Generate final pipeline execution summary", step_13)
    logger.info("FULL SHOPSPHERE PIPELINE COMPLETED SUCCESSFULLY (13/13 steps PASS)")
    return state


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Execute the complete ShopSphere Data Integration Pipeline.")
    parser.add_argument("--root", type=Path, default=ROOT_DIR)
    args = parser.parse_args()
    run_pipeline(args.root.resolve())
