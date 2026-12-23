"""Member 4: Orchestrate parent-before-child idempotent loading of all six ShopSphere tables."""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.database import new_batch_id
from src.database.create_tables import create_tables
from src.database.db_config import DEFAULT_ROOT, load_db_config
from src.database.load_customers import load_customers
from src.database.load_deliveries import load_deliveries
from src.database.load_order_items import load_order_items
from src.database.load_orders import load_orders
from src.database.load_payments import load_payments
from src.database.load_products import load_products


def load_all_data(root: Path = DEFAULT_ROOT, ensure_schema: bool = True) -> list[dict]:
    """Load Customers & Products first, then Orders, then Order_Items, Payments, Deliveries."""
    cfg = load_db_config(root=root)
    if ensure_schema:
        create_tables(root=root)

    batch_id = new_batch_id("shopsphere")
    print(f"Starting ShopSphere MySQL load batch_id={batch_id} on {cfg.host}:{cfg.port}/{cfg.database}")

    # Parent tables before child tables to satisfy foreign key constraints
    loaders = [
        load_customers,
        load_products,
        load_orders,
        load_order_items,
        load_payments,
        load_deliveries,
    ]
    results = [loader(root=root, config=cfg, batch_id=batch_id) for loader in loaders]

    out_dir = root / "reports" / "database"
    out_dir.mkdir(parents=True, exist_ok=True)
    audit_path = out_dir / "last_load_summary.csv"
    with audit_path.open("w", encoding="utf-8", newline="") as handle:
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
        writer.writerows(results)

    print(f"Load complete. Summary written to {audit_path}")
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Load all cleaned ShopSphere CSVs into MySQL.")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--skip-schema", action="store_true")
    args = parser.parse_args()
    load_all_data(args.root.resolve(), ensure_schema=not args.skip_schema)
