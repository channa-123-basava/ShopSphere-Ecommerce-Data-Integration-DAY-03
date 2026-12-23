"""Member 4: Idempotent loader for Customers table."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.database import empty_to_none, stage_and_upsert_table
from src.database.db_config import DEFAULT_ROOT, DatabaseConfig


def load_customers(
    root: Path = DEFAULT_ROOT,
    config: DatabaseConfig | None = None,
    batch_id: str | None = None,
) -> dict:
    """Stage and upsert Customers from data/cleaned/customers_clean.csv."""
    return stage_and_upsert_table(
        root=root,
        config=config,
        batch_id=batch_id,
        table_name="Customers",
        staging_table="stg_customers",
        pk_column="customer_id",
        csv_rel_path="data/cleaned/customers_clean.csv",
        sql_load_rel_path="sql/load/load_customers.sql",
        columns=[
            "customer_id",
            "customer_name",
            "email",
            "mobile_number",
            "city",
            "registration_date",
        ],
        row_mapper=lambda r: {
            "customer_id": r["customer_id"].strip(),
            "customer_name": r["customer_name"].strip(),
            "email": empty_to_none(r.get("email")),
            "mobile_number": empty_to_none(r.get("mobile_number")),
            "city": empty_to_none(r.get("city")),
            "registration_date": empty_to_none(r.get("registration_date")),
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Load Customers into MySQL.")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    args = parser.parse_args()
    load_customers(args.root.resolve())
