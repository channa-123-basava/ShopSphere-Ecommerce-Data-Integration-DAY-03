"""Member 4: Idempotent loader for Order_Items table."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.database import empty_to_none, stage_and_upsert_table
from src.database.db_config import DEFAULT_ROOT, DatabaseConfig


def load_order_items(
    root: Path = DEFAULT_ROOT,
    config: DatabaseConfig | None = None,
    batch_id: str | None = None,
) -> dict:
    """Stage and upsert Order_Items from data/cleaned/order_items_clean.csv."""
    return stage_and_upsert_table(
        root=root,
        config=config,
        batch_id=batch_id,
        table_name="Order_Items",
        staging_table="stg_order_items",
        pk_column="order_item_id",
        csv_rel_path="data/cleaned/order_items_clean.csv",
        sql_load_rel_path="sql/load/load_order_items.sql",
        columns=[
            "order_item_id",
            "order_id",
            "product_id",
            "quantity",
            "unit_price",
            "line_amount",
        ],
        row_mapper=lambda r: {
            "order_item_id": r["order_item_id"].strip(),
            "order_id": r["order_id"].strip(),
            "product_id": empty_to_none(r.get("product_id")),
            "quantity": int(r["quantity"]) if empty_to_none(r.get("quantity")) is not None else None,
            "unit_price": empty_to_none(r.get("unit_price")),
            "line_amount": empty_to_none(r.get("line_amount")),
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Load Order_Items into MySQL.")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    args = parser.parse_args()
    load_order_items(args.root.resolve())
