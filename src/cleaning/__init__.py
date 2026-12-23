"""Member 3: Shared data cleaning, standardization, and quarantine helpers."""

from __future__ import annotations

import csv
import json
import re
from collections import defaultdict
from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
from typing import Iterable

DEFAULT_ROOT = Path(__file__).resolve().parents[2]

CENT = Decimal("0.01")
MAX_MONEY = Decimal("9999999999.99")
MAX_AMOUNT = Decimal("999999999999.99")
DATE_FORMATS = ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d-%b-%Y")

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")

QUARANTINE_FIELDS = [
    "source_file",
    "source_row",
    "business_key",
    "rejection_reason",
    "rejection_type",
    "action_taken",
    "raw_record",
]

STATUS_ALIASES = {
    "order": {"canceled": "cancelled", "in transit": "shipped"},
    "payment": {"success": "successful"},
    "delivery": {"in transit": "in_transit"},
}
ALLOWED_STATUSES = {
    "order": {"placed", "confirmed", "processing", "shipped", "delivered", "cancelled", "returned", "pending"},
    "payment": {"successful", "failed", "pending", "refunded"},
    "delivery": {"pending", "dispatched", "in_transit", "delivered", "returned", "failed"},
}


def read_csv_rows(path: Path) -> list[dict[str, str]]:
    """Read CSV file as string dictionaries preserving blanks."""
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv_rows(path: Path, fieldnames: list[str], rows: list[dict]) -> None:
    """Write dictionaries to CSV with consistent header and LF line endings."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def standardize_text(value: str) -> str:
    """Trim surrounding whitespace and collapse repeated internal spaces."""
    return " ".join(str(value or "").strip().split())


def standardize_mobile(value: str) -> str:
    """Keep last 10 numeric digits when at least 10 digits exist; otherwise empty string."""
    digits = re.sub(r"\D", "", str(value or ""))
    return digits[-10:] if len(digits) >= 10 else ""


def standardize_email(value: str) -> str:
    """Trim, lowercase, and validate basic email format; empty if blank or malformed."""
    cleaned = str(value or "").strip().lower()
    if not cleaned:
        return ""
    return cleaned if EMAIL_RE.match(cleaned) else ""


def load_city_map(root: Path = DEFAULT_ROOT) -> dict[str, str]:
    """Load case-insensitive city standardization lookup from reference CSV."""
    rows = read_csv_rows(root / "data" / "reference" / "city_standardization.csv")
    return {
        row["raw_city"].strip().casefold(): row["canonical_city"].strip()
        for row in rows
        if row.get("raw_city", "").strip() and row.get("canonical_city", "").strip()
    }


def standardize_city(value: str, city_map: dict[str, str]) -> tuple[str, bool]:
    """Standardize city name via lookup table; returns (standardized_city, mapped_flag)."""
    trimmed = standardize_text(value)
    if not trimmed:
        return "", False
    key = trimmed.casefold()
    if key in city_map:
        return city_map[key], True
    return trimmed, False


def standardize_date(value: str) -> str:
    """Parse supported date formats (day-first for slash/dash numeric dates) into YYYY-MM-DD."""
    text = str(value or "").strip()
    if not text:
        return ""
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            continue
    return ""


def parse_integer(value: str, positive_only: bool = True) -> str:
    """Cast string to validated integer string; reject negative, zero (if positive_only), or non-numeric."""
    text = str(value or "").strip()
    if not text:
        return ""
    try:
        dec = Decimal(text)
        min_val = 1 if positive_only else 0
        if not dec.is_finite() or dec != dec.to_integral_value() or dec < min_val or dec > 2147483647:
            return ""
        return str(int(dec))
    except (InvalidOperation, ValueError, OverflowError):
        return ""


def parse_decimal_money(value: str, allow_zero: bool = True, limit: Decimal = MAX_MONEY) -> str:
    """Cast monetary string to 2-decimal INR string; reject negatives, NaN, placeholders, or overflow."""
    text = str(value or "").strip()
    if not text:
        return ""
    try:
        dec = Decimal(text)
        if not dec.is_finite() or dec < 0 or (not allow_zero and dec == 0) or dec > limit:
            return ""
        quantized = dec.quantize(CENT, rounding=ROUND_HALF_UP)
        if dec != quantized:
            return ""
        return f"{quantized:.2f}"
    except (InvalidOperation, ValueError):
        return ""


def standardize_status(value: str, domain: str) -> str:
    """Normalize status value for order, payment, or delivery domain."""
    normalized = " ".join(str(value or "").lower().split())
    mapped = STATUS_ALIASES[domain].get(normalized, normalized)
    return mapped if mapped in ALLOWED_STATUSES[domain] else ""


def make_quarantine_entry(
    source_file: str,
    source_row: int | str,
    business_key: str,
    rejection_reason: str,
    rejection_type: str,
    action_taken: str,
    raw_record: dict,
) -> dict[str, str]:
    """Build standardized quarantine audit dictionary."""
    return {
        "source_file": source_file,
        "source_row": str(source_row),
        "business_key": str(business_key),
        "rejection_reason": rejection_reason,
        "rejection_type": rejection_type,
        "action_taken": action_taken,
        "raw_record": json.dumps(raw_record, ensure_ascii=False, sort_keys=True),
    }


def deduplicate_by_key(
    rows: Iterable[dict[str, str]],
    key_fn,
    source_file: str,
    start_row: int = 2,
) -> tuple[list[tuple[int, dict[str, str]]], list[dict[str, str]]]:
    """Remove exact duplicates by business key and quarantine conflicting duplicates or missing keys."""
    groups: dict[str, list[tuple[int, dict[str, str]]]] = defaultdict(list)
    for row_num, row in enumerate(rows, start=start_row):
        groups[str(key_fn(row) or "").strip()].append((row_num, row))

    accepted: list[tuple[int, dict[str, str]]] = []
    quarantined: list[dict[str, str]] = []

    for key, grp in groups.items():
        distinct = {tuple(sorted((k, str(v).strip()) for k, v in r.items())) for _, r in grp}
        if not key or len(distinct) > 1:
            reason = "MISSING_BUSINESS_KEY" if not key else "CONFLICTING_DUPLICATE_KEY"
            for row_num, raw_row in grp:
                quarantined.append(
                    make_quarantine_entry(
                        source_file=source_file,
                        source_row=row_num,
                        business_key=key,
                        rejection_reason=reason,
                        rejection_type="ROW_REJECTED",
                        action_taken="quarantined_full_row",
                        raw_record=raw_row,
                    )
                )
            continue

        accepted.append(grp[0])
        for row_num, dup_row in grp[1:]:
            quarantined.append(
                make_quarantine_entry(
                    source_file=source_file,
                    source_row=row_num,
                    business_key=key,
                    rejection_reason="EXACT_DUPLICATE",
                    rejection_type="ROW_DEDUPLICATED",
                    action_taken="removed_exact_duplicate",
                    raw_record=dup_row,
                )
            )
    return accepted, quarantined
