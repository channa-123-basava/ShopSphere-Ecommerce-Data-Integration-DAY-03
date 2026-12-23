"""Member 4: Environment-driven MySQL database configuration (never hardcodes secrets)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

DEFAULT_ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class DatabaseConfig:
    """Validated MySQL connection settings loaded from environment / .env."""

    host: str
    port: int
    database: str
    staging_database: str
    user: str
    password: str
    root_password: str


def load_db_config(root: Path = DEFAULT_ROOT, require_password: bool = True) -> DatabaseConfig:
    """Load database settings from .env and environment variables."""
    env_path = root / ".env"
    if env_path.exists():
        load_dotenv(env_path, override=False)

    host = os.getenv("DB_HOST", "127.0.0.1").strip()
    port_raw = os.getenv("MYSQL_HOST_PORT") or os.getenv("DB_PORT") or "3308"
    port = int(port_raw.strip())
    database = (os.getenv("DB_NAME") or os.getenv("MYSQL_DATABASE") or "ShopSphere_Ecommerce_DB").strip()
    staging_database = os.getenv("STAGING_DB_NAME", "ShopSphere_Staging").strip()
    user = (os.getenv("DB_USER") or os.getenv("MYSQL_USER") or "shopsphere_user").strip()
    password = os.getenv("DB_PASSWORD") or os.getenv("MYSQL_PASSWORD") or ""
    root_password = os.getenv("MYSQL_ROOT_PASSWORD") or ""

    if require_password and not password and not root_password:
        raise ValueError(
            "Database credentials not found. Copy .env.example to .env and configure DB_PASSWORD / MYSQL_ROOT_PASSWORD."
        )

    return DatabaseConfig(
        host=host,
        port=port,
        database=database,
        staging_database=staging_database,
        user=user,
        password=password,
        root_password=root_password,
    )
