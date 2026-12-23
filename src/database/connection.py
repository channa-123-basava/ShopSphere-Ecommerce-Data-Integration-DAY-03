"""Member 4: Reliable MySQL 8.0 connection, transaction, retry, and SQL file runner."""

from __future__ import annotations

import time
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

import pymysql
from pymysql.cursors import DictCursor

from src.database.db_config import DEFAULT_ROOT, DatabaseConfig, load_db_config


def get_connection(
    config: DatabaseConfig | None = None,
    use_database: bool = True,
    as_root: bool = False,
    root: Path = DEFAULT_ROOT,
) -> pymysql.connections.Connection:
    """Create a PyMySQL connection with autocommit disabled and strict SQL mode."""
    cfg = config or load_db_config(root=root)
    user = "root" if as_root else cfg.user
    pwd = cfg.root_password if as_root else cfg.password
    kwargs = {
        "host": cfg.host,
        "port": cfg.port,
        "user": user,
        "password": pwd,
        "charset": "utf8mb4",
        "autocommit": False,
        "cursorclass": DictCursor,
        "connect_timeout": 10,
        "read_timeout": 60,
        "write_timeout": 60,
        "init_command": "SET SESSION sql_mode='STRICT_TRANS_TABLES,NO_ZERO_IN_DATE,NO_ZERO_DATE,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION'",
    }
    if use_database:
        kwargs["database"] = cfg.database
    return pymysql.connect(**kwargs)


def wait_for_mysql(
    config: DatabaseConfig | None = None,
    timeout_seconds: int = 60,
    as_root: bool = False,
    root: Path = DEFAULT_ROOT,
) -> bool:
    """Poll MySQL until it accepts connections or timeout expires."""
    cfg = config or load_db_config(root=root)
    deadline = time.monotonic() + timeout_seconds
    last_err: Exception | None = None
    while time.monotonic() < deadline:
        try:
            conn = get_connection(cfg, use_database=False, as_root=as_root, root=root)
            try:
                with conn.cursor() as cur:
                    cur.execute("SELECT 1 AS ok")
                    row = cur.fetchone()
                    if row and row["ok"] == 1:
                        return True
            finally:
                conn.close()
        except Exception as exc:
            last_err = exc
            time.sleep(2)
    raise TimeoutError(f"MySQL at {cfg.host}:{cfg.port} did not become ready within {timeout_seconds}s: {last_err}")


@contextmanager
def transaction(conn: pymysql.connections.Connection) -> Iterator[pymysql.cursors.DictCursor]:
    """Context-managed database transaction that commits on success and rolls back on failure."""
    cursor = conn.cursor()
    try:
        yield cursor
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()


def split_sql_statements(sql_text: str) -> list[str]:
    """Split SQL script into individual non-empty statements while respecting string literals and comments."""
    statements: list[str] = []
    buf: list[str] = []
    in_single = False
    in_double = False
    i = 0
    n = len(sql_text)

    while i < n:
        ch = sql_text[i]
        nxt = sql_text[i + 1] if i + 1 < n else ""

        if not in_single and not in_double and ch == "-" and nxt == "-":
            # Skip single-line SQL comment
            while i < n and sql_text[i] != "\n":
                i += 1
            continue
        if not in_single and not in_double and ch == "/" and nxt == "*":
            # Skip block comment
            i += 2
            while i + 1 < n and not (sql_text[i] == "*" and sql_text[i + 1] == "/"):
                i += 1
            i += 2
            continue

        if ch == "'" and not in_double:
            if in_single and i > 0 and sql_text[i - 1] == "\\" and (i < 2 or sql_text[i - 2] != "\\"):
                pass
            else:
                in_single = not in_single
        elif ch == '"' and not in_single:
            if in_double and i > 0 and sql_text[i - 1] == "\\":
                pass
            else:
                in_double = not in_double

        if ch == ";" and not in_single and not in_double:
            stmt = "".join(buf).strip()
            if stmt:
                statements.append(stmt)
            buf = []
        else:
            buf.append(ch)
        i += 1

    tail = "".join(buf).strip()
    if tail:
        statements.append(tail)
    return statements


def execute_sql_file(conn: pymysql.connections.Connection, sql_path: Path) -> int:
    """Execute all SQL statements in a .sql file inside a transaction."""
    sql_text = sql_path.read_text(encoding="utf-8")
    statements = split_sql_statements(sql_text)
    executed = 0
    with transaction(conn) as cur:
        for stmt in statements:
            cur.execute(stmt)
            executed += 1
    return executed
