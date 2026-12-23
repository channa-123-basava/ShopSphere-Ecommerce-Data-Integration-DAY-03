"""Member 4: Shared staging, hashing, and idempotent upsert utilities."""

from __future__ import annotations

import csv
import hashlib
import json
import logging
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from src.database.connection import execute_sql_file, get_connection, transaction
from src.database.db_config import DEFAULT_ROOT, DatabaseConfig, load_db_config

logger = logging.getLogger("shopsphere.database")


def read_clean_csv(path: Path) -> list[dict[str, str]]:
    """Read cleaned CSV file preserving exact string cells."""
    if not path.exists():
        raise FileNotFoundError(f"Cleaned dataset not found: {path}")
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def compute_record_hash(payload: dict) -> str:
    """Compute stable SHA-256 hash of a normalized record for change detection."""
    serialized = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def empty_to_none(val: str | None):
    """Convert blank CSV cells strictly to Python None (SQL NULL)."""
    if val is None:
        return None
    stripped = str(val).strip()
    return stripped if stripped != "" else None


def new_batch_id(prefix: str = "batch") -> str:
    """Generate a unique batch identifier."""
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return f"{prefix}_{ts}_{uuid.uuid4().hex[:8]}"


def stage_and_upsert_table(
    *,
    root: Path = DEFAULT_ROOT,
    config: DatabaseConfig | None = None,
    batch_id: str | None = None,
    table_name: str,
    staging_table: str,
    pk_column: str,
    csv_rel_path: str,
    sql_load_rel_path: str,
    columns: list[str],
    row_mapper: Callable[[dict[str, str]], dict],
) -> dict:
    """Stage cleaned CSV rows with SHA-256 record_hash and run idempotent SQL upsert."""
    cfg = config or load_db_config(root=root)
    bid = batch_id or new_batch_id(table_name.lower())
    csv_path = root / csv_rel_path
    sql_path = root / sql_load_rel_path
    raw_rows = read_clean_csv(csv_path)

    mapped_rows = []
    for raw_row in raw_rows:
        norm = row_mapper(raw_row)
        norm["record_hash"] = compute_record_hash(norm)
        mapped_rows.append(norm)

    staged_cols = ["batch_id", *columns, "record_hash"]
    placeholders = ", ".join(["%s"] * len(staged_cols))
    stage_sql = (
        f"INSERT INTO {cfg.staging_database}.{staging_table} "
        f"({', '.join(staged_cols)}) VALUES ({placeholders})"
    )

    conn = get_connection(cfg, use_database=True, root=root)
    rows_inserted = 0
    rows_updated = 0
    rows_unchanged = 0

    try:
        with transaction(conn) as cur:
            # Snapshot existing PK -> record_hash for accurate audit accounting
            cur.execute(f"SELECT {pk_column}, record_hash FROM {cfg.database}.{table_name}")
            existing_hashes = {r[pk_column]: r["record_hash"] for r in cur.fetchall()}

            for item in mapped_rows:
                pk_val = item[pk_column]
                if pk_val not in existing_hashes:
                    rows_inserted += 1
                elif existing_hashes[pk_val] != item["record_hash"]:
                    rows_updated += 1
                else:
                    rows_unchanged += 1

            # Insert into staging table
            stage_tuples = [
                tuple([bid, *[item[c] for c in columns], item["record_hash"]])
                for item in mapped_rows
            ]
            if stage_tuples:
                cur.executemany(stage_sql, stage_tuples)

            # Set @batch_id and execute committed SQL merge script
            cur.execute("SET @batch_id = %s", (bid,))

        # Run SQL file inside its own transaction (keeps @batch_id in same session!)
        execute_sql_file(conn, sql_path)

        # Log audit row
        with transaction(conn) as cur:
            cur.execute(
                f"""
                INSERT INTO {cfg.staging_database}.etl_batch_audit
                  (batch_id, table_name, source_file, rows_staged, rows_inserted, rows_updated, rows_unchanged, rows_failed, status, completed_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, 0, 'SUCCESS', CURRENT_TIMESTAMP)
                ON DUPLICATE KEY UPDATE
                  rows_staged = VALUES(rows_staged),
                  rows_inserted = VALUES(rows_inserted),
                  rows_updated = VALUES(rows_updated),
                  rows_unchanged = VALUES(rows_unchanged),
                  status = 'SUCCESS',
                  completed_at = CURRENT_TIMESTAMP
                """,
                (bid, table_name, csv_rel_path, len(mapped_rows), rows_inserted, rows_updated, rows_unchanged),
            )
    except Exception as exc:
        logger.exception("Failed loading table %s in batch %s", table_name, bid)
        # Record failure safely in audit log without breaking rollback
        try:
            err_conn = get_connection(cfg, use_database=True, root=root)
            with transaction(err_conn) as err_cur:
                err_cur.execute(
                    f"""
                    INSERT INTO {cfg.staging_database}.etl_batch_audit
                      (batch_id, table_name, source_file, rows_staged, rows_failed, status, error_message, completed_at)
                    VALUES (%s, %s, %s, %s, %s, 'FAILED', %s, CURRENT_TIMESTAMP)
                    ON DUPLICATE KEY UPDATE
                      status = 'FAILED', error_message = VALUES(error_message), completed_at = CURRENT_TIMESTAMP
                    """,
                    (bid, table_name, csv_rel_path, len(mapped_rows), len(mapped_rows), str(exc)[:1000]),
                )
            err_conn.close()
        except Exception:
            pass
        raise
    finally:
        conn.close()

    result = {
        "batch_id": bid,
        "table_name": table_name,
        "source_file": csv_rel_path,
        "rows_staged": len(mapped_rows),
        "rows_inserted": rows_inserted,
        "rows_updated": rows_updated,
        "rows_unchanged": rows_unchanged,
        "status": "SUCCESS",
    }
    print(
        f"[{table_name:11s}] staged={result['rows_staged']:3d} "
        f"inserted={rows_inserted:3d} updated={rows_updated:3d} unchanged={rows_unchanged:3d}"
    )
    return result
