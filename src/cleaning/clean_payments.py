"""Member 3: Clean and validate payment transactions."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.cleaning import (
    DEFAULT_ROOT,
    MAX_AMOUNT,
    deduplicate_by_key,
    make_quarantine_entry,
    parse_decimal_money,
    read_csv_rows,
    standardize_date,
    standardize_status,
    standardize_text,
    write_csv_rows,
)
from src.integration import resolve_order_reference

PAYMENTS_CLEAN_FIELDS = [
    "payment_id",
    "order_id",
    "order_reference_raw",
    "payment_date",
    "payment_method",
    "payment_amount",
    "payment_status",
]


def clean_payments(
    root: Path = DEFAULT_ROOT,
    valid_order_ids: set[str] | None = None,
) -> tuple[list[dict[str, str]], list[dict[str, str]], dict]:
    """Deduplicate, standardize, and validate payment transactions."""
    if valid_order_ids is None:
        orders_path = root / "data" / "cleaned" / "orders_clean.csv"
        if not orders_path.exists():
            orders_path = root / "data" / "processed" / "unified_orders.csv"
        valid_order_ids = {r["order_id"].strip() for r in read_csv_rows(orders_path)}

    raw_rows = read_csv_rows(root / "data" / "raw" / "payments.csv")
    accepted_rows, quarantine = deduplicate_by_key(
        raw_rows, lambda r: r.get("payment_id", ""), "payments.csv"
    )

    cleaned: list[dict[str, str]] = []
    field_rejections = 0

    for row_num, row in accepted_rows:
        pid = row["payment_id"].strip()
        raw_ref = row.get("order_reference", "").strip()
        candidate_oid = resolve_order_reference(raw_ref)
        oid = candidate_oid if candidate_oid in valid_order_ids else ""

        if not oid:
            field_rejections += 1
            quarantine.append(
                make_quarantine_entry(
                    "payments.csv",
                    row_num,
                    pid,
                    "ORPHAN_ORDER_REFERENCE",
                    "FIELD_NULLIFIED",
                    "retained_null_order_id_for_reconciliation",
                    row,
                )
            )

        pdate = standardize_date(row.get("payment_date", ""))
        pamt = parse_decimal_money(row.get("payment_amount", ""), allow_zero=True, limit=MAX_AMOUNT)
        pstatus = standardize_status(row.get("payment_status", ""), "payment")

        if not pdate:
            field_rejections += 1
            quarantine.append(
                make_quarantine_entry(
                    "payments.csv",
                    row_num,
                    pid,
                    "INVALID_PAYMENT_DATE",
                    "FIELD_NULLIFIED",
                    "retained_null_payment_date",
                    row,
                )
            )
        if not pamt:
            field_rejections += 1
            quarantine.append(
                make_quarantine_entry(
                    "payments.csv",
                    row_num,
                    pid,
                    "INVALID_OR_NEGATIVE_PAYMENT_AMOUNT",
                    "FIELD_NULLIFIED",
                    "retained_null_payment_amount",
                    row,
                )
            )
        if not pstatus:
            quarantine.append(
                make_quarantine_entry(
                    "payments.csv",
                    row_num,
                    pid,
                    "INVALID_PAYMENT_STATUS",
                    "ROW_REJECTED",
                    "quarantined_full_row",
                    row,
                )
            )
            continue

        cleaned.append(
            {
                "payment_id": pid,
                "order_id": oid,
                "order_reference_raw": raw_ref,
                "payment_date": pdate,
                "payment_method": standardize_text(row.get("payment_method", "")),
                "payment_amount": pamt,
                "payment_status": pstatus,
            }
        )

    stats = {
        "dataset": "payments",
        "raw_rows": len(raw_rows),
        "clean_rows": len(cleaned),
        "removed_or_merged_rows": len(raw_rows) - len(cleaned),
        "field_rejections_nullified": field_rejections,
        "quarantine_entries": len(quarantine),
    }
    return cleaned, quarantine, stats


def main(root: Path = DEFAULT_ROOT) -> list[dict[str, str]]:
    """Run payments cleaning and write payments_clean.csv."""
    cleaned, quarantine, stats = clean_payments(root)
    write_csv_rows(root / "data" / "cleaned" / "payments_clean.csv", PAYMENTS_CLEAN_FIELDS, cleaned)
    print(f"Cleaned payments: {stats}")
    return cleaned


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Clean payments dataset.")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    args = parser.parse_args()
    main(args.root.resolve())
