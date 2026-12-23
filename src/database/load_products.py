"""Member 4: Idempotent loader for Products table."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.database import empty_to_none, stage_and_upsert_table
from src.database.db_config import DEFAULT_ROOT, DatabaseConfig


def load_products(
    root: Path = DEFAULT_ROOT,
    config: DatabaseConfig | None = None,
    batch_id: str | None = None,
) -> dict:
    """Stage and upsert Products from data/cleaned/products_clean.csv."""
    return stage_and_upsert_table(
        root=root,
        config=config,
        batch_id=batch_id,
        table_name="Products",
        staging_table="stg_products",
        pk_column="product_id",
        csv_rel_path="data/cleaned/products_clean.csv",
        sql_load_rel_path="sql/load/load_products.sql",
        columns=[
            "product_id",
            "product_name",
            "category",
            "brand",
            "unit_price",
            "stock_quantity",
        ],
        row_mapper=lambda r: {
            "product_id": r["product_id"].strip(),
            "product_name": r["product_name"].strip(),
            "category": empty_to_none(r.get("category")),
            "brand": empty_to_none(r.get("brand")),
            "unit_price": empty_to_none(r.get("unit_price")),
            "stock_quantity": int(r["stock_quantity"]) if empty_to_none(r.get("stock_quantity")) is not None else None,
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Load Products into MySQL.")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    args = parser.parse_args()
    load_products(args.root.resolve())
