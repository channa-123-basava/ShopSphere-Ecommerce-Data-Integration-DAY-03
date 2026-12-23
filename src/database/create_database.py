"""Member 4: Create ShopSphere_Ecommerce_DB and ShopSphere_Staging in MySQL 8.0."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.database.connection import execute_sql_file, get_connection, transaction, wait_for_mysql
from src.database.db_config import DEFAULT_ROOT, load_db_config


def create_database(root: Path = DEFAULT_ROOT) -> None:
    """Ensure ShopSphere databases exist and application user holds required privileges."""
    cfg = load_db_config(root=root)
    use_root = bool(cfg.root_password)
    wait_for_mysql(cfg, timeout_seconds=60, as_root=use_root, root=root)

    conn = get_connection(cfg, use_database=False, as_root=use_root, root=root)
    try:
        execute_sql_file(conn, root / "sql" / "schema" / "create_database.sql")
        if use_root and cfg.user and cfg.user != "root":
            with transaction(conn) as cur:
                cur.execute(f"GRANT ALL PRIVILEGES ON `{cfg.database}`.* TO %s@'%%'", (cfg.user,))
                cur.execute(f"GRANT ALL PRIVILEGES ON `{cfg.staging_database}`.* TO %s@'%%'", (cfg.user,))
                cur.execute("FLUSH PRIVILEGES")
    finally:
        conn.close()
    print(f"Databases '{cfg.database}' and '{cfg.staging_database}' ready at {cfg.host}:{cfg.port}.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Create ShopSphere MySQL databases.")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    args = parser.parse_args()
    create_database(args.root.resolve())
