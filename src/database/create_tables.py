"""Member 4: Create all six core tables, staging tables, indexes, and constraints."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.database.connection import execute_sql_file, get_connection
from src.database.create_database import create_database
from src.database.db_config import DEFAULT_ROOT, load_db_config


def create_tables(root: Path = DEFAULT_ROOT) -> None:
    """Apply table DDL, secondary indexes, and PK/FK/CHECK constraints idempotently."""
    cfg = load_db_config(root=root)
    create_database(root=root)
    conn = get_connection(cfg, use_database=True, root=root)
    try:
        execute_sql_file(conn, root / "sql" / "schema" / "create_tables.sql")
        execute_sql_file(conn, root / "sql" / "schema" / "indexes.sql")
        execute_sql_file(conn, root / "sql" / "schema" / "constraints.sql")
    finally:
        conn.close()
    print("Core tables, staging tables, indexes, and constraints verified successfully.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Create ShopSphere MySQL tables, indexes, and constraints.")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    args = parser.parse_args()
    create_tables(args.root.resolve())
