"""Member 3: Clean and validate delivery records."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.cleaning import (
    DEFAULT_ROOT,
    deduplicate_by_key,
    make_quarantine_entry,
    read_csv_rows,
    standardize_date,
    standardize_status,
    standardize_text,
    write_csv_rows,
)
from src.integration import resolve_order_reference

DELIVERIES_CLEAN_FIELDS = [
    "delivery_id",
    "order_id",
    "order_reference_raw",
    "courier_partner",
    "dispatch_date",
    "delivery_date",
    "delivery_status",
]


def clean_deliveries(
    root: Path = DEFAULT_ROOT,
    valid_order_ids: set[str] | None = None,
) -> tuple[list[dict[str, str]], list[dict[str, str]], dict]:
    """Deduplicate, standardize dates/statuses, check chronology, and validate delivery records."""
    if valid_order_ids is None:
        orders_path = root / "data" / "cleaned" / "orders_clean.csv"
        if not orders_path.exists():
            orders_path = root / "data" / "processed" / "unified_orders.csv"
        valid_order_ids = {r["order_id"].strip() for r in read_csv_rows(orders_path)}

    raw_rows = read_csv_rows(root / "data" / "raw" / "deliveries.csv")
    accepted_rows, quarantine = deduplicate_by_key(
        raw_rows, lambda r: r.get("delivery_id", ""), "deliveries.csv"
    )

    cleaned: list[dict[str, str]] = []
    field_rejections = 0

    for row_num, row in accepted_rows:
        did = row["delivery_id"].strip()
        raw_ref = row.get("order_reference", "").strip()
        candidate_oid = resolve_order_reference(raw_ref)
        oid = candidate_oid if candidate_oid in valid_order_ids else ""

        if not oid:
            field_rejections += 1
            quarantine.append(
                make_quarantine_entry(
                    "deliveries.csv",
                    row_num,
                    did,
                    "ORPHAN_ORDER_REFERENCE",
                    "FIELD_NULLIFIED",
                    "retained_null_order_id_for_reconciliation",
                    row,
                )
            )

        dispatch_dt = standardize_date(row.get("dispatch_date", ""))
        delivery_dt = standardize_date(row.get("delivery_date", ""))
        dstatus = standardize_status(row.get("delivery_status", ""), "delivery")

        if row.get("dispatch_date", "").strip() and not dispatch_dt:
            field_rejections += 1
            quarantine.append(
                make_quarantine_entry(
                    "deliveries.csv",
                    row_num,
                    did,
                    "INVALID_DISPATCH_DATE",
                    "FIELD_NULLIFIED",
                    "retained_null_dispatch_date",
                    row,
                )
            )
        if row.get("delivery_date", "").strip() and not delivery_dt:
            field_rejections += 1
            quarantine.append(
                make_quarantine_entry(
                    "deliveries.csv",
                    row_num,
                    did,
                    "INVALID_DELIVERY_DATE",
                    "FIELD_NULLIFIED",
                    "retained_null_delivery_date",
                    row,
                )
            )
        if dispatch_dt and delivery_dt and delivery_dt < dispatch_dt:
            field_rejections += 1
            quarantine.append(
                make_quarantine_entry(
                    "deliveries.csv",
                    row_num,
                    did,
                    "INVALID_DELIVERY_CHRONOLOGY",
                    "FIELD_NULLIFIED",
                    "retained_null_delivery_date",
                    row,
                )
            )
            delivery_dt = ""

        if not dstatus:
            quarantine.append(
                make_quarantine_entry(
                    "deliveries.csv",
                    row_num,
                    did,
                    "INVALID_DELIVERY_STATUS",
                    "ROW_REJECTED",
                    "quarantined_full_row",
                    row,
                )
            )
            continue

        cleaned.append(
            {
                "delivery_id": did,
                "order_id": oid,
                "order_reference_raw": raw_ref,
                "courier_partner": standardize_text(row.get("courier_partner", "")),
                "dispatch_date": dispatch_dt,
                "delivery_date": delivery_dt,
                "delivery_status": dstatus,
            }
        )

    stats = {
        "dataset": "deliveries",
        "raw_rows": len(raw_rows),
        "clean_rows": len(cleaned),
        "removed_or_merged_rows": len(raw_rows) - len(cleaned),
        "field_rejections_nullified": field_rejections,
        "quarantine_entries": len(quarantine),
    }
    return cleaned, quarantine, stats


def main(root: Path = DEFAULT_ROOT) -> list[dict[str, str]]:
    """Run delivery cleaning and write deliveries_clean.csv."""
    cleaned, quarantine, stats = clean_deliveries(root)
    write_csv_rows(root / "data" / "cleaned" / "deliveries_clean.csv", DELIVERIES_CLEAN_FIELDS, cleaned)
    print(f"Cleaned deliveries: {stats}")
    return cleaned


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Clean deliveries dataset.")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    args = parser.parse_args()
    main(args.root.resolve())
