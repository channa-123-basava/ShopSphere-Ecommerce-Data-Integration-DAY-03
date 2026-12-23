"""Member 4: Idempotent loader for Orders table."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.database import empty_to_none, stage_and_upsert_table
from src.database.db_config import DEFAULT_ROOT, DatabaseConfig


def load_orders(
    root: Path = DEFAULT_ROOT,
    config: DatabaseConfig | None = None,
    batch_id: str | None = None,
) -> dict:
    """Stage and upsert Orders from data/cleaned/orders_clean.csv."""
    return stage_and_upsert_table(
        root=root,
        config=config,
        batch_id=batch_id,
        table_name="Orders",
        staging_table="stg_orders",
        pk_column="order_id",
        csv_rel_path="data/cleaned/orders_clean.csv",
        sql_load_rel_path="sql/load/load_orders.sql",
        columns=[
            "order_id",
            "source_order_id",
            "customer_id",
            "source_system",
            "order_date",
            "order_status",
            "total_amount",
        ],
        row_mapper=lambda r: {
            "order_id": r["order_id"].strip(),
            "source_order_id": r["source_order_id"].strip(),
            "customer_id": empty_to_none(r.get("customer_id")),
            "source_system": r["source_system"].strip().lower(),
            "order_date": r["order_date"].strip(),
            "order_status": r["order_status"].strip().lower(),
            "total_amount": empty_to_none(r.get("total_amount")),
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Load Orders into MySQL.")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    args = parser.parse_args()
    load_orders(args.root.resolve())
