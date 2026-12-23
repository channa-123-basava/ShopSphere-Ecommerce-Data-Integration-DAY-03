"""Member 4: Idempotent loader for Deliveries table."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.database import empty_to_none, stage_and_upsert_table
from src.database.db_config import DEFAULT_ROOT, DatabaseConfig


def load_deliveries(
    root: Path = DEFAULT_ROOT,
    config: DatabaseConfig | None = None,
    batch_id: str | None = None,
) -> dict:
    """Stage and upsert Deliveries from data/cleaned/deliveries_clean.csv."""
    return stage_and_upsert_table(
        root=root,
        config=config,
        batch_id=batch_id,
        table_name="Deliveries",
        staging_table="stg_deliveries",
        pk_column="delivery_id",
        csv_rel_path="data/cleaned/deliveries_clean.csv",
        sql_load_rel_path="sql/load/load_deliveries.sql",
        columns=[
            "delivery_id",
            "order_id",
            "order_reference_raw",
            "courier_partner",
            "dispatch_date",
            "delivery_date",
            "delivery_status",
        ],
        row_mapper=lambda r: {
            "delivery_id": r["delivery_id"].strip(),
            "order_id": empty_to_none(r.get("order_id")),
            "order_reference_raw": r["order_reference_raw"].strip(),
            "courier_partner": empty_to_none(r.get("courier_partner")),
            "dispatch_date": empty_to_none(r.get("dispatch_date")),
            "delivery_date": empty_to_none(r.get("delivery_date")),
            "delivery_status": r["delivery_status"].strip().lower(),
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Load Deliveries into MySQL.")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    args = parser.parse_args()
    load_deliveries(args.root.resolve())
