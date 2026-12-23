"""Member 3: Clean and standardize customer master data."""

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
    load_city_map,
    make_quarantine_entry,
    read_csv_rows,
    standardize_city,
    standardize_date,
    standardize_email,
    standardize_mobile,
    standardize_text,
    write_csv_rows,
)

CUSTOMER_CLEAN_FIELDS = [
    "customer_id",
    "customer_name",
    "email",
    "mobile_number",
    "city",
    "registration_date",
]


def clean_customers(root: Path = DEFAULT_ROOT) -> tuple[list[dict[str, str]], list[dict[str, str]], dict]:
    """Deduplicate, standardize, and merge canonical customers using approved crosswalks."""
    raw_rows = read_csv_rows(root / "data" / "raw" / "customers.csv")
    crosswalk_rows = read_csv_rows(root / "data" / "reference" / "customer_identity_crosswalk.csv")
    city_map = load_city_map(root)

    id_to_canonical = {
        r["customer_id"].strip(): r["canonical_customer_id"].strip()
        for r in crosswalk_rows
        if r.get("customer_id", "").strip() and r.get("canonical_customer_id", "").strip()
    }

    accepted_rows, quarantine = deduplicate_by_key(
        raw_rows, lambda r: r.get("customer_id", ""), "customers.csv"
    )

    canonical_ids = {
        r["customer_id"].strip()
        for _, r in accepted_rows
        if id_to_canonical.get(r["customer_id"].strip()) == r["customer_id"].strip()
        and standardize_text(r.get("customer_name", ""))
    }

    cleaned: list[dict[str, str]] = []
    field_rejections = 0

    for row_num, row in accepted_rows:
        cid = row["customer_id"].strip()
        canonical = id_to_canonical.get(cid, "")
        if canonical not in canonical_ids:
            quarantine.append(
                make_quarantine_entry(
                    "customers.csv",
                    row_num,
                    cid,
                    "UNRESOLVED_CUSTOMER_MASTER",
                    "ROW_REJECTED",
                    "quarantined_full_row",
                    row,
                )
            )
            continue

        if cid != canonical:
            quarantine.append(
                make_quarantine_entry(
                    "customers.csv",
                    row_num,
                    cid,
                    "APPROVED_CUSTOMER_ALIAS",
                    "ROW_MERGED",
                    f"merged_into_{canonical}",
                    row,
                )
            )
            continue

        name = standardize_text(row.get("customer_name", ""))
        if not name:
            quarantine.append(
                make_quarantine_entry(
                    "customers.csv",
                    row_num,
                    cid,
                    "MISSING_CUSTOMER_NAME",
                    "ROW_REJECTED",
                    "quarantined_full_row",
                    row,
                )
            )
            continue

        email = standardize_email(row.get("email", ""))
        mobile = standardize_mobile(row.get("mobile_number", ""))
        city, city_mapped = standardize_city(row.get("city", ""), city_map)
        reg_date = standardize_date(row.get("registration_date", ""))

        for field_name, val, reason in (
            ("email", email, "MISSING_OR_INVALID_EMAIL"),
            ("mobile_number", mobile, "MISSING_OR_INVALID_MOBILE_NUMBER"),
            ("city", city, "MISSING_OR_INVALID_CITY"),
            ("registration_date", reg_date, "MISSING_OR_INVALID_REGISTRATION_DATE"),
        ):
            if not val:
                field_rejections += 1
                quarantine.append(
                    make_quarantine_entry(
                        "customers.csv",
                        row_num,
                        cid,
                        reason,
                        "FIELD_NULLIFIED",
                        f"retained_null_{field_name}",
                        row,
                    )
                )
        if row.get("city", "").strip() and not city_mapped:
            quarantine.append(
                make_quarantine_entry(
                    "customers.csv",
                    row_num,
                    cid,
                    "UNMAPPED_CITY_NAME",
                    "FIELD_REVIEW",
                    "retained_trimmed_city",
                    row,
                )
            )

        cleaned.append(
            {
                "customer_id": canonical,
                "customer_name": name,
                "email": email,
                "mobile_number": mobile,
                "city": city,
                "registration_date": reg_date,
            }
        )

    stats = {
        "dataset": "customers",
        "raw_rows": len(raw_rows),
        "clean_rows": len(cleaned),
        "removed_or_merged_rows": len(raw_rows) - len(cleaned),
        "field_rejections_nullified": field_rejections,
        "quarantine_entries": len(quarantine),
    }
    return cleaned, quarantine, stats


def main(root: Path = DEFAULT_ROOT) -> list[dict[str, str]]:
    """Run customer cleaning and write customers_clean.csv."""
    cleaned, quarantine, stats = clean_customers(root)
    write_csv_rows(root / "data" / "cleaned" / "customers_clean.csv", CUSTOMER_CLEAN_FIELDS, cleaned)
    print(f"Cleaned customers: {stats}")
    return cleaned


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Clean customers dataset.")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    args = parser.parse_args()
    main(args.root.resolve())
