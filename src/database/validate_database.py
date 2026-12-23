"""Member 4: Validate MySQL schema, keys, counts, amounts, idempotency, and run core SQL KPIs."""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.database.connection import get_connection, split_sql_statements
from src.database.db_config import DEFAULT_ROOT, load_db_config

EXPECTED_SCHEMA = {
    "Customers": ["customer_id", "customer_name", "email", "mobile_number", "city", "registration_date"],
    "Products": ["product_id", "product_name", "category", "brand", "unit_price", "stock_quantity"],
    "Orders": ["order_id", "source_order_id", "customer_id", "source_system", "order_date", "order_status", "total_amount"],
    "Order_Items": ["order_item_id", "order_id", "product_id", "quantity", "unit_price", "line_amount"],
    "Payments": ["payment_id", "order_id", "order_reference_raw", "payment_date", "payment_method", "payment_amount", "payment_status"],
    "Deliveries": ["delivery_id", "order_id", "order_reference_raw", "courier_partner", "dispatch_date", "delivery_date", "delivery_status"],
}


def _read_csv_count(path: Path) -> int:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return sum(1 for _ in csv.DictReader(handle))


def run_analytics_queries(root: Path = DEFAULT_ROOT) -> list[dict]:
    """Execute all 16 core analytics queries in sql/analytics/core_kpis.sql and return results."""
    cfg = load_db_config(root=root)
    sql_text = (root / "sql" / "analytics" / "core_kpis.sql").read_text(encoding="utf-8")
    statements = [
        s for s in split_sql_statements(sql_text)
        if not s.strip().upper().startswith("USE ")
    ]
    conn = get_connection(cfg, use_database=True, root=root)
    outputs = []
    try:
        with conn.cursor() as cur:
            for idx, stmt in enumerate(statements, start=1):
                cur.execute(stmt)
                rows = cur.fetchall()
                outputs.append({"query_number": idx, "row_count": len(rows), "rows": rows})
    finally:
        conn.close()
    return outputs


def validate_database(root: Path = DEFAULT_ROOT) -> dict:
    """Run exhaustive validation checks against ShopSphere_Ecommerce_DB and write reports."""
    cfg = load_db_config(root=root)
    conn = get_connection(cfg, use_database=True, root=root)
    checks: list[dict[str, str]] = []

    def record(name: str, passed: bool, detail: str) -> None:
        checks.append({"check_name": name, "status": "PASS" if passed else "FAIL", "detail": detail})
        if not passed:
            raise AssertionError(f"Database validation failed [{name}]: {detail}")

    try:
        with conn.cursor() as cur:
            # 1. Exactly the 6 core base tables exist (BI reporting views are excluded)
            cur.execute("SHOW FULL TABLES WHERE Table_type = 'BASE TABLE'")
            tables = {next(iter(r.values())) for r in cur.fetchall()}
            record(
                "core_six_tables_exist",
                set(EXPECTED_SCHEMA.keys()).issubset(tables) and len(tables) == 6,
                f"tables={sorted(tables)}",
            )

            # 2. Required columns exist on every table
            for table, req_cols in EXPECTED_SCHEMA.items():
                cur.execute(f"SHOW COLUMNS FROM `{table}`")
                actual_cols = {r["Field"] for r in cur.fetchall()}
                missing = [c for c in req_cols if c not in actual_cols]
                record(f"columns_{table}", not missing, f"missing={missing or 'none'}")

            # 3. Primary keys & foreign keys exist in INFORMATION_SCHEMA
            cur.execute(
                """
                SELECT TABLE_NAME, CONSTRAINT_TYPE, COUNT(*) AS cnt
                FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS
                WHERE TABLE_SCHEMA = %s
                GROUP BY TABLE_NAME, CONSTRAINT_TYPE
                """,
                (cfg.database,),
            )
            constraints = {(r["TABLE_NAME"], r["CONSTRAINT_TYPE"]): r["cnt"] for r in cur.fetchall()}
            for t in EXPECTED_SCHEMA:
                record(f"pk_{t}", constraints.get((t, "PRIMARY KEY"), 0) == 1, f"pk_count={constraints.get((t, 'PRIMARY KEY'), 0)}")
            fk_total = sum(v for (t, ctype), v in constraints.items() if ctype == "FOREIGN KEY")
            record("foreign_keys_declared", fk_total == 5, f"fk_count={fk_total}")

            # 4. Record counts match cleaned CSVs
            expected_counts = {
                "Customers": _read_csv_count(root / "data/cleaned/customers_clean.csv"),
                "Products": _read_csv_count(root / "data/cleaned/products_clean.csv"),
                "Orders": _read_csv_count(root / "data/cleaned/orders_clean.csv"),
                "Order_Items": _read_csv_count(root / "data/cleaned/order_items_clean.csv"),
                "Payments": _read_csv_count(root / "data/cleaned/payments_clean.csv"),
                "Deliveries": _read_csv_count(root / "data/cleaned/deliveries_clean.csv"),
            }
            actual_counts = {}
            for table, exp in expected_counts.items():
                cur.execute(f"SELECT COUNT(*) AS cnt FROM `{table}`")
                actual = cur.fetchone()["cnt"]
                actual_counts[table] = actual
                record(f"count_{table}", actual == exp, f"actual={actual}, expected={exp}")

            # 5. Execute SQL validation scripts
            for val_file in (
                "validate_foreign_keys.sql",
                "validate_duplicates.sql",
            ):
                stmts = [
                    s for s in split_sql_statements((root / "sql/validation" / val_file).read_text(encoding="utf-8"))
                    if not s.strip().upper().startswith("USE ")
                ]
                for stmt in stmts:
                    cur.execute(stmt)
                    for row in cur.fetchall():
                        vals = list(row.values())
                        record(f"{val_file}:{vals[0]}", int(vals[1]) == 0, f"violations={vals[1]}")

            # 6. Validate amounts script (2 checks should be 0 violations, 3rd confirms 2 mismatches preserved)
            amt_stmts = [
                s for s in split_sql_statements((root / "sql/validation/validate_amounts.sql").read_text(encoding="utf-8"))
                if not s.strip().upper().startswith("USE ")
            ]
            for stmt in amt_stmts:
                cur.execute(stmt)
                amt_rows = {r["check_name"]: int(r["count_val"]) for r in cur.fetchall()}
                record("line_amount_formula_match", amt_rows["line_amount_formula_mismatch"] == 0, f"mismatches={amt_rows['line_amount_formula_mismatch']}")
                record("order_total_matches_items", amt_rows["order_total_vs_items_mismatch"] == 0, f"mismatches={amt_rows['order_total_vs_items_mismatch']}")
                record("payment_mismatches_preserved", amt_rows["preserved_payment_mismatches"] == 2, f"preserved={amt_rows['preserved_payment_mismatches']}")

            # 7. Website & Mobile orders distinguishable
            cur.execute("SELECT source_system, COUNT(*) AS cnt FROM Orders GROUP BY source_system")
            src_split = {r["source_system"]: r["cnt"] for r in cur.fetchall()}
            record(
                "source_system_split",
                src_split == {"website": 40, "mobile": 30},
                f"split={src_split}",
            )

            # 8. Orphan & NULL FK retention verified
            cur.execute("SELECT COUNT(*) AS cnt FROM Orders WHERE customer_id IS NULL")
            null_cust_orders = cur.fetchone()["cnt"]
            cur.execute("SELECT COUNT(*) AS cnt FROM Order_Items WHERE product_id IS NULL")
            null_prod_items = cur.fetchone()["cnt"]
            cur.execute("SELECT COUNT(*) AS cnt FROM Payments WHERE order_id IS NULL")
            orphan_pay = cur.fetchone()["cnt"]
            cur.execute("SELECT COUNT(*) AS cnt FROM Deliveries WHERE order_id IS NULL")
            orphan_delv = cur.fetchone()["cnt"]
            record(
                "nullable_fk_preservation",
                null_cust_orders == 2 and null_prod_items == 2 and orphan_pay == 1 and orphan_delv == 1,
                f"null_cust_orders={null_cust_orders}, null_prod_items={null_prod_items}, orphan_pay={orphan_pay}, orphan_delv={orphan_delv}",
            )
    finally:
        conn.close()

    # 9. Run all 16 core analytics queries
    analytics = run_analytics_queries(root=root)
    record("core_analytics_16_queries", len(analytics) == 16 and all(q["row_count"] >= 1 for q in analytics), f"executed={len(analytics)}")

    # Write validation reports
    out_dir = root / "reports" / "database"
    out_dir.mkdir(parents=True, exist_ok=True)
    with (out_dir / "database_validation_results.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["check_name", "status", "detail"], lineterminator="\n")
        writer.writeheader()
        writer.writerows(checks)

    analytics_txt = []
    for q in analytics:
        analytics_txt.append(f"=== QUERY {q['query_number']:02d} ({q['row_count']} rows) ===")
        for row in q["rows"]:
            analytics_txt.append(str(row))
        analytics_txt.append("")
    (out_dir / "core_analytics_results.txt").write_text("\n".join(analytics_txt), encoding="utf-8")

    md = [
        "# ShopSphere MySQL Database Validation Report",
        "",
        f"- **Host / Port:** `{cfg.host}:{cfg.port}` (Container port `3306`)",
        f"- **Database:** `{cfg.database}`",
        f"- **Staging Schema:** `{cfg.staging_database}`",
        "",
        "## Loaded Table Record Counts",
        "| Table | Loaded Rows |",
        "|---|---:|",
    ]
    for tbl, cnt in actual_counts.items():
        md.append(f"| `{tbl}` | {cnt} |")
    md.extend(
        [
            "",
            "## Validation Checks",
            "| Check | Status | Detail |",
            "|---|---|---|",
        ]
    )
    for c in checks:
        md.append(f"| `{c['check_name']}` | **{c['status']}** | `{c['detail']}` |")
    (out_dir / "database_validation_report.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    print(f"DATABASE VALIDATION PASS: {len(checks)}/{len(checks)} checks passed; counts={actual_counts}")
    return {"checks": checks, "counts": actual_counts, "analytics": analytics}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Validate ShopSphere MySQL database and run analytics.")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    args = parser.parse_args()
    validate_database(args.root.resolve())
