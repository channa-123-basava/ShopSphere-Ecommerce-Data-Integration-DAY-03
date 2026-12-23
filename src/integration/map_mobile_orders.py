"""Member 2: Map mobile_orders.csv to canonical unified order records."""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.integration import (
    DEFAULT_ROOT,
    MAX_AMOUNT,
    UNIFIED_ORDER_FIELDS,
    normalize_order_status,
    parse_iso_date,
    parse_nonnegative_money,
    parse_positive_int,
    read_csv_rows,
)
from src.integration.map_customers import CustomerMatcher, build_customer_matcher
from src.integration.map_products import ProductMatcher, build_product_matcher


def map_mobile_orders(
    root: Path = DEFAULT_ROOT,
    customer_matcher: CustomerMatcher | None = None,
    product_matcher: ProductMatcher | None = None,
) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    """Transform mobile_orders.csv into canonical unified orders and record mapping exceptions."""
    customer_matcher = customer_matcher or build_customer_matcher(root)
    product_matcher = product_matcher or build_product_matcher(root)
    raw_rows = read_csv_rows(root / "data" / "raw" / "mobile_orders.csv")

    grouped: dict[str, list[tuple[int, dict[str, str]]]] = defaultdict(list)
    for row_num, row in enumerate(raw_rows, start=2):
        grouped[row.get("mobile_order_id", "").strip()].append((row_num, row))

    orders: list[dict[str, str]] = []
    exceptions: list[dict[str, str]] = []

    def add_exc(row_num: int, key: str, raw_row: dict[str, str], issue_code: str, detail: str, action: str) -> None:
        exceptions.append(
            {
                "source_file": "mobile_orders.csv",
                "source_row": str(row_num),
                "source_system": "mobile",
                "source_key": key,
                "issue_code": issue_code,
                "detail": detail,
                "action": action,
                "raw_record": json.dumps(raw_row, ensure_ascii=False, sort_keys=True),
            }
        )

    for key, group in grouped.items():
        distinct = {tuple(sorted(r.items())) for _, r in group}
        if not key or len(distinct) > 1:
            code = "MISSING_ORDER_KEY" if not key else "CONFLICTING_DUPLICATE_ORDER"
            for row_num, raw_row in group:
                add_exc(row_num, key, raw_row, code, "Conflicting or missing mobile_order_id", "quarantined")
            continue

        row_num, row = group[0]
        for dup_row_num, dup_row in group[1:]:
            add_exc(dup_row_num, key, dup_row, "EXACT_DUPLICATE", "Exact duplicate mobile order row", "removed_duplicate")

        order_id = f"MOB-{key}"
        raw_mobile = row.get("customer_mobile", "").strip()
        cust_id, cust_status = customer_matcher.resolve_mobile_customer(raw_mobile)
        if not cust_id:
            add_exc(row_num, key, row, cust_status, f"Unresolved customer_mobile={raw_mobile}", "retained_null_customer_id")

        raw_item = row.get("item_code", "").strip()
        prod_id, prod_status = product_matcher.resolve_mobile_item(raw_item)
        if not prod_id:
            add_exc(row_num, key, row, prod_status, f"Unmapped item_code={raw_item}", "retained_null_product_id")

        order_date = parse_iso_date(row.get("purchase_date", ""))
        qty = parse_positive_int(row.get("item_quantity", ""))
        price = parse_nonnegative_money(row.get("selling_price", ""))
        status = normalize_order_status(row.get("status", ""))
        amount = parse_nonnegative_money(str(Decimal(qty) * Decimal(price)), MAX_AMOUNT) if qty and price else ""

        if not qty:
            add_exc(row_num, key, row, "INVALID_QUANTITY", f"Invalid item_quantity={row.get('item_quantity', '')}", "retained_null_field")
        if not price:
            add_exc(row_num, key, row, "INVALID_UNIT_PRICE", f"Invalid selling_price={row.get('selling_price', '')}", "retained_null_field")
        if not order_date or not status:
            add_exc(row_num, key, row, "INVALID_ORDER_DATE_OR_STATUS", "Missing/invalid purchase_date or status", "quarantined")
            continue

        orders.append(
            dict(
                zip(
                    UNIFIED_ORDER_FIELDS,
                    [order_id, "mobile", key, cust_id, prod_id, order_date, qty, price, amount, status],
                )
            )
        )

    return orders, exceptions


if __name__ == "__main__":
    mapped_orders, exc = map_mobile_orders(DEFAULT_ROOT)
    print(f"Mapped mobile orders: {len(mapped_orders)} | exceptions: {len(exc)}")
