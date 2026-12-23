"""Member 3: Clean and validate product master data."""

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
    parse_decimal_money,
    parse_integer,
    read_csv_rows,
    standardize_text,
    write_csv_rows,
)

PRODUCT_CLEAN_FIELDS = [
    "product_id",
    "product_name",
    "category",
    "brand",
    "unit_price",
    "stock_quantity",
]


def clean_products(root: Path = DEFAULT_ROOT) -> tuple[list[dict[str, str]], list[dict[str, str]], dict]:
    """Deduplicate, standardize, and validate product master records."""
    raw_rows = read_csv_rows(root / "data" / "raw" / "products.csv")
    accepted_rows, quarantine = deduplicate_by_key(
        raw_rows, lambda r: r.get("product_id", ""), "products.csv"
    )

    cleaned: list[dict[str, str]] = []
    field_rejections = 0

    for row_num, row in accepted_rows:
        pid = row["product_id"].strip()
        name = standardize_text(row.get("product_name", ""))
        if not name:
            quarantine.append(
                make_quarantine_entry(
                    "products.csv",
                    row_num,
                    pid,
                    "MISSING_PRODUCT_NAME",
                    "ROW_REJECTED",
                    "quarantined_full_row",
                    row,
                )
            )
            continue

        price = parse_decimal_money(row.get("unit_price", ""), allow_zero=True)
        stock = parse_integer(row.get("stock_quantity", ""), positive_only=False)

        if not price:
            field_rejections += 1
            quarantine.append(
                make_quarantine_entry(
                    "products.csv",
                    row_num,
                    pid,
                    "INVALID_UNIT_PRICE",
                    "FIELD_NULLIFIED",
                    "retained_null_unit_price",
                    row,
                )
            )
        if not stock:
            field_rejections += 1
            quarantine.append(
                make_quarantine_entry(
                    "products.csv",
                    row_num,
                    pid,
                    "INVALID_STOCK_QUANTITY",
                    "FIELD_NULLIFIED",
                    "retained_null_stock_quantity",
                    row,
                )
            )

        cleaned.append(
            {
                "product_id": pid,
                "product_name": name,
                "category": standardize_text(row.get("category", "")),
                "brand": standardize_text(row.get("brand", "")),
                "unit_price": price,
                "stock_quantity": stock,
            }
        )

    stats = {
        "dataset": "products",
        "raw_rows": len(raw_rows),
        "clean_rows": len(cleaned),
        "removed_or_merged_rows": len(raw_rows) - len(cleaned),
        "field_rejections_nullified": field_rejections,
        "quarantine_entries": len(quarantine),
    }
    return cleaned, quarantine, stats


def main(root: Path = DEFAULT_ROOT) -> list[dict[str, str]]:
    """Run product cleaning and write products_clean.csv."""
    cleaned, quarantine, stats = clean_products(root)
    write_csv_rows(root / "data" / "cleaned" / "products_clean.csv", PRODUCT_CLEAN_FIELDS, cleaned)
    print(f"Cleaned products: {stats}")
    return cleaned


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Clean products dataset.")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    args = parser.parse_args()
    main(args.root.resolve())
