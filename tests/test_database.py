"""Integration and persistence tests for Member 4 MySQL database implementation."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pymysql
import pytest

from src.database.connection import get_connection, transaction, wait_for_mysql
from src.database.db_config import load_db_config
from src.database.load_all_data import load_all_data
from src.database.validate_database import validate_database

ROOT = Path(__file__).resolve().parents[1]


def test_schema_fk_and_rollback_safety():
    cfg = load_db_config(ROOT)
    conn = get_connection(cfg, use_database=True, root=ROOT)
    try:
        # Attempt invalid FK insert inside transaction and verify rollback leaves no trace
        with pytest.raises(pymysql.MySQLError):
            with transaction(conn) as cur:
                cur.execute(
                    "INSERT INTO Order_Items (order_item_id, order_id, product_id, quantity, unit_price, line_amount, record_hash) "
                    "VALUES ('BAD-ITEM-01', 'NON-EXISTENT-ORDER', 'PROD101', 1, 100.00, 100.00, REPEAT('a', 64))"
                )
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS cnt FROM Order_Items WHERE order_item_id = 'BAD-ITEM-01'")
            assert cur.fetchone()["cnt"] == 0

        # Attempt negative unit_price CHECK constraint violation
        with pytest.raises(pymysql.MySQLError):
            with transaction(conn) as cur:
                cur.execute(
                    "INSERT INTO Products (product_id, product_name, unit_price, record_hash) "
                    "VALUES ('PROD998', 'Invalid Neg Price', -10.00, REPEAT('b', 64))"
                )
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS cnt FROM Products WHERE product_id = 'PROD998'")
            assert cur.fetchone()["cnt"] == 0
    finally:
        conn.close()


def test_idempotent_reloading_no_duplicates():
    load_all_data(ROOT, ensure_schema=True)
    second_run = load_all_data(ROOT, ensure_schema=False)
    for item in second_run:
        assert item["rows_inserted"] == 0, f"Unexpected insert on rerun for {item['table_name']}"
        assert item["rows_updated"] == 0, f"Unexpected update on rerun for {item['table_name']}"
        assert item["rows_unchanged"] == item["rows_staged"]


def test_validate_database_passes():
    res = validate_database(ROOT)
    assert res["counts"] == {
        "Customers": 25,
        "Products": 12,
        "Orders": 70,
        "Order_Items": 70,
        "Payments": 69,
        "Deliveries": 69,
    }


def test_docker_restart_persistence():
    # Restart MySQL container and confirm volume preserves all records
    proc = subprocess.run(
        ["docker", "compose", "restart", "mysql"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"Docker restart failed: {proc.stderr}"
    cfg = load_db_config(ROOT)
    wait_for_mysql(cfg, timeout_seconds=60, as_root=True, root=ROOT)
    res = validate_database(ROOT)
    assert res["counts"]["Orders"] == 70
    assert res["counts"]["Order_Items"] == 70


def test_change_detection_updates_when_hash_changes():
    from src.database import new_batch_id
    from src.database.load_customers import load_customers

    cfg = load_db_config(ROOT)
    conn = get_connection(cfg, use_database=True, root=ROOT)
    try:
        # Simulate stale hash on C001 to verify hash-based incremental update detects and refreshes it
        with transaction(conn) as cur:
            cur.execute("UPDATE Customers SET city = 'TempCity', record_hash = REPEAT('0', 64) WHERE customer_id = 'C001'")
    finally:
        conn.close()

    res = load_customers(ROOT, config=cfg, batch_id=new_batch_id("hash_test"))
    assert res["rows_updated"] == 1
    assert res["rows_inserted"] == 0
    assert res["rows_unchanged"] == 24

    conn = get_connection(cfg, use_database=True, root=ROOT)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT city, COUNT(*) AS cnt FROM Customers WHERE customer_id = 'C001' GROUP BY city")
            row = cur.fetchone()
            assert row["city"] == "Bengaluru" and row["cnt"] == 1
    finally:
        conn.close()

