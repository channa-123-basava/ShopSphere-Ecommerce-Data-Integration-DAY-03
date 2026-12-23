"""Member 4: Idempotent loader for Payments table."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.database import empty_to_none, stage_and_upsert_table
from src.database.db_config import DEFAULT_ROOT, DatabaseConfig


def load_payments(
    root: Path = DEFAULT_ROOT,
    config: DatabaseConfig | None = None,
    batch_id: str | None = None,
) -> dict:
    """Stage and upsert Payments from data/cleaned/payments_clean.csv."""
    return stage_and_upsert_table(
        root=root,
        config=config,
        batch_id=batch_id,
        table_name="Payments",
        staging_table="stg_payments",
        pk_column="payment_id",
        csv_rel_path="data/cleaned/payments_clean.csv",
        sql_load_rel_path="sql/load/load_payments.sql",
        columns=[
            "payment_id",
            "order_id",
            "order_reference_raw",
            "payment_date",
            "payment_method",
            "payment_amount",
            "payment_status",
        ],
        row_mapper=lambda r: {
            "payment_id": r["payment_id"].strip(),
            "order_id": empty_to_none(r.get("order_id")),
            "order_reference_raw": r["order_reference_raw"].strip(),
            "payment_date": empty_to_none(r.get("payment_date")),
            "payment_method": empty_to_none(r.get("payment_method")),
            "payment_amount": empty_to_none(r.get("payment_amount")),
            "payment_status": r["payment_status"].strip().lower(),
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Load Payments into MySQL.")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    args = parser.parse_args()
    load_payments(args.root.resolve())
