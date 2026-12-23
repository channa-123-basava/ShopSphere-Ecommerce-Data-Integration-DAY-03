"""Member 3: Clean integrated orders and derive relational Orders and Order_Items tables."""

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
    standardize_date,
    standardize_status,
    write_csv_rows,
)
from src.cleaning.calculate_order_amounts import calculate_line_amount, compute_order_totals
from src.cleaning.clean_customers import clean_customers
from src.cleaning.clean_products import clean_products

ORDERS_CLEAN_FIELDS = [
    "order_id",
    "source_order_id",
    "customer_id",
    "source_system",
    "order_date",
    "order_status",
    "total_amount",
]

ORDER_ITEMS_CLEAN_FIELDS = [
    "order_item_id",
    "order_id",
    "product_id",
    "quantity",
    "unit_price",
    "line_amount",
]


def clean_orders(
    root: Path = DEFAULT_ROOT,
    valid_customer_ids: set[str] | None = None,
    valid_product_ids: set[str] | None = None,
) -> tuple[list[dict[str, str]], list[dict[str, str]], list[dict[str, str]], dict]:
    """Validate and clean unified_orders.csv into orders_clean.csv and order_items_clean.csv."""
    if valid_customer_ids is None:
        custs, _, _ = clean_customers(root)
        valid_customer_ids = {r["customer_id"] for r in custs}
    if valid_product_ids is None:
        prods, _, _ = clean_products(root)
        valid_product_ids = {r["product_id"] for r in prods}

    unified_path = root / "data" / "processed" / "unified_orders.csv"
    raw_unified = read_csv_rows(unified_path)

    accepted_rows, quarantine = deduplicate_by_key(
        raw_unified,
        lambda r: f"{r.get('source_system', '').strip()}:{r.get('source_order_id', '').strip()}",
        "unified_orders.csv",
    )

    clean_order_headers: list[dict[str, str]] = []
    clean_order_items: list[dict[str, str]] = []
    field_rejections = 0

    for row_num, row in accepted_rows:
        oid = row.get("order_id", "").strip()
        src_sys = row.get("source_system", "").strip().lower()
        src_oid = row.get("source_order_id", "").strip()
        if not oid or not src_oid or src_sys not in ("website", "mobile"):
            quarantine.append(
                make_quarantine_entry(
                    "unified_orders.csv",
                    row_num,
                    oid or src_oid,
                    "INVALID_ORDER_IDENTIFIER_OR_SOURCE",
                    "ROW_REJECTED",
                    "quarantined_full_row",
                    row,
                )
            )
            continue

        order_date = standardize_date(row.get("order_date", ""))
        order_status = standardize_status(row.get("order_status", ""), "order")
        if not order_date or not order_status:
            quarantine.append(
                make_quarantine_entry(
                    "unified_orders.csv",
                    row_num,
                    oid,
                    "INVALID_ORDER_DATE_OR_STATUS",
                    "ROW_REJECTED",
                    "quarantined_full_row",
                    row,
                )
            )
            continue

        cid = row.get("customer_id", "").strip()
        if not cid or cid not in valid_customer_ids:
            field_rejections += 1
            quarantine.append(
                make_quarantine_entry(
                    f"{src_sys}_orders.csv",
                    row_num,
                    src_oid,
                    "UNMATCHED_CUSTOMER_REFERENCE",
                    "FIELD_NULLIFIED",
                    "retained_null_customer_id",
                    row,
                )
            )
            cid = ""

        pid = row.get("product_id", "").strip()
        if not pid or pid not in valid_product_ids:
            field_rejections += 1
            quarantine.append(
                make_quarantine_entry(
                    f"{src_sys}_orders.csv",
                    row_num,
                    src_oid,
                    "UNMATCHED_PRODUCT_REFERENCE",
                    "FIELD_NULLIFIED",
                    "retained_null_product_id",
                    row,
                )
            )
            pid = ""

        qty = parse_integer(row.get("quantity", ""), positive_only=True)
        unit_price = parse_decimal_money(row.get("unit_price", ""), allow_zero=True)
        line_amount = calculate_line_amount(qty, unit_price)

        if not qty:
            field_rejections += 1
            quarantine.append(
                make_quarantine_entry(
                    f"{src_sys}_orders.csv",
                    row_num,
                    src_oid,
                    "INVALID_OR_NEGATIVE_QUANTITY",
                    "FIELD_NULLIFIED",
                    "retained_null_quantity",
                    row,
                )
            )
        if not unit_price:
            field_rejections += 1
            quarantine.append(
                make_quarantine_entry(
                    f"{src_sys}_orders.csv",
                    row_num,
                    src_oid,
                    "INVALID_OR_NEGATIVE_UNIT_PRICE",
                    "FIELD_NULLIFIED",
                    "retained_null_unit_price",
                    row,
                )
            )

        clean_order_items.append(
            {
                "order_item_id": f"{oid}-01",
                "order_id": oid,
                "product_id": pid,
                "quantity": qty,
                "unit_price": unit_price,
                "line_amount": line_amount,
            }
        )
        clean_order_headers.append(
            {
                "order_id": oid,
                "source_order_id": src_oid,
                "customer_id": cid,
                "source_system": src_sys,
                "order_date": order_date,
                "order_status": order_status,
                "total_amount": "",
            }
        )

    totals = compute_order_totals(clean_order_items)
    for order_row in clean_order_headers:
        order_row["total_amount"] = totals.get(order_row["order_id"], "")

    stats = {
        "dataset": "orders",
        "raw_rows": len(raw_unified),
        "clean_rows": len(clean_order_headers),
        "clean_item_rows": len(clean_order_items),
        "removed_or_merged_rows": len(raw_unified) - len(clean_order_headers),
        "field_rejections_nullified": field_rejections,
        "quarantine_entries": len(quarantine),
    }
    return clean_order_headers, clean_order_items, quarantine, stats


def main(root: Path = DEFAULT_ROOT) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    """Run order cleaning and write orders_clean.csv and order_items_clean.csv."""
    orders, items, quarantine, stats = clean_orders(root)
    write_csv_rows(root / "data" / "cleaned" / "orders_clean.csv", ORDERS_CLEAN_FIELDS, orders)
    write_csv_rows(root / "data" / "cleaned" / "order_items_clean.csv", ORDER_ITEMS_CLEAN_FIELDS, items)
    print(f"Cleaned orders: {stats}")
    return orders, items


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Clean unified orders into Orders and Order_Items.")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    args = parser.parse_args()
    main(args.root.resolve())
