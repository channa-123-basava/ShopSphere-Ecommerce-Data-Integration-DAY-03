"""Member 2: Website and Mobile Order Integration package."""

from __future__ import annotations

import csv
import re
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

DEFAULT_ROOT = Path(__file__).resolve().parents[2]

UNIFIED_ORDER_FIELDS = [
    "order_id",
    "source_system",
    "source_order_id",
    "customer_id",
    "product_id",
    "order_date",
    "quantity",
    "unit_price",
    "order_amount",
    "order_status",
]

DATE_FORMATS = ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d-%b-%Y")
CENT = Decimal("0.01")
MAX_MONEY = Decimal("9999999999.99")
MAX_AMOUNT = Decimal("999999999999.99")

ORDER_STATUS_ALIASES = {
    "canceled": "cancelled",
    "in transit": "shipped",
}
ALLOWED_ORDER_STATUSES = {
    "placed",
    "confirmed",
    "processing",
    "shipped",
    "delivered",
    "cancelled",
    "returned",
    "pending",
}


def read_csv_rows(path: Path) -> list[dict[str, str]]:
    """Read a CSV file preserving raw string values."""
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv_rows(path: Path, fieldnames: list[str], rows: list[dict]) -> None:
    """Write rows deterministically to CSV with LF line endings."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def normalize_mobile(value: str) -> str:
    """Keep last 10 numeric digits when at least 10 digits are present."""
    digits = re.sub(r"\D", "", str(value or ""))
    return digits[-10:] if len(digits) >= 10 else ""


def parse_iso_date(value: str) -> str:
    """Parse supported date formats (day-first for numeric slash/dash) into YYYY-MM-DD."""
    text = str(value or "").strip()
    if not text:
        return ""
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            continue
    return ""


def parse_positive_int(value: str) -> str:
    """Parse positive integer quantity; return blank string if invalid."""
    text = str(value or "").strip()
    if not text:
        return ""
    try:
        dec = Decimal(text)
        if not dec.is_finite() or dec != dec.to_integral_value() or dec <= 0 or dec > 2147483647:
            return ""
        return str(int(dec))
    except (InvalidOperation, ValueError, OverflowError):
        return ""


def parse_nonnegative_money(value: str, limit: Decimal = MAX_MONEY) -> str:
    """Parse non-negative monetary decimal rounded to 2 decimal places; blank if invalid."""
    text = str(value or "").strip()
    if not text:
        return ""
    try:
        dec = Decimal(text)
        if not dec.is_finite() or dec < 0 or dec > limit or dec != dec.quantize(CENT):
            return ""
        return f"{dec:.2f}"
    except (InvalidOperation, ValueError):
        return ""


def normalize_order_status(value: str) -> str:
    """Normalize order status according to project contract."""
    cleaned = " ".join(str(value or "").lower().split())
    mapped = ORDER_STATUS_ALIASES.get(cleaned, cleaned)
    return mapped if mapped in ALLOWED_ORDER_STATUSES else ""


def resolve_order_reference(order_ref: str) -> str:
    """Map payment/delivery order_reference (WEBxxxx/MOBxxxx) to canonical order_id."""
    ref = str(order_ref or "").strip()
    if ref.startswith("WEB"):
        return f"WEB-{ref}"
    if ref.startswith("MOB"):
        return f"MOB-{ref}"
    return ""
