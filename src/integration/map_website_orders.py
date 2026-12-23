"""Member 2: Map website_orders.csv to canonical unified order records."""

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


def map_website_orders(
    root: Path = DEFAULT_ROOT,
    customer_matcher: CustomerMatcher | None = None,
    product_matcher: ProductMatcher | None = None,
) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    """Transform website_orders.csv into canonical unified orders and record mapping exceptions."""
    customer_matcher = customer_matcher or build_customer_matcher(root)
    product_matcher = product_matcher or build_product_matcher(root)
    raw_rows = read_csv_rows(root / "data" / "raw" / "website_orders.csv")

    grouped: dict[str, list[tuple[int, dict[str, str]]]] = defaultdict(list)
    for row_num, row in enumerate(raw_rows, start=2):
        grouped[row.get("website_order_id", "").strip()].append((row_num, row))

    orders: list[dict[str, str]] = []
    exceptions: list[dict[str, str]] = []

    def add_exc(row_num: int, key: str, raw_row: dict[str, str], issue_code: str, detail: str, action: str) -> None:
        exceptions.append(
            {
                "source_file": "website_orders.csv",
                "source_row": str(row_num),
                "source_system": "website",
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
                add_exc(row_num, key, raw_row, code, "Conflicting or missing website_order_id", "quarantined")
            continue

        row_num, row = group[0]
        for dup_row_num, dup_row in group[1:]:
            add_exc(dup_row_num, key, dup_row, "EXACT_DUPLICATE", "Exact duplicate website order row", "removed_duplicate")

        order_id = f"WEB-{key}"
        raw_cust = row.get("customer_id", "").strip()
        cust_id, cust_status = customer_matcher.resolve_website_customer(raw_cust)
        if not cust_id:
            add_exc(row_num, key, row, cust_status, f"Unresolved website customer_id={raw_cust}", "retained_null_customer_id")
        elif raw_cust != cust_id:
            add_exc(row_num, key, row, "RESOLVED_CUSTOMER_ALIAS", f"Mapped alias {raw_cust} -> {cust_id}", "mapped_via_crosswalk")

        raw_prod = row.get("product_id", "").strip()
        prod_id, prod_status = product_matcher.resolve_website_product(raw_prod)
        if not prod_id:
            add_exc(row_num, key, row, prod_status, f"Unresolved website product_id={raw_prod}", "retained_null_product_id")

        order_date = parse_iso_date(row.get("order_date", ""))
        qty = parse_positive_int(row.get("quantity", ""))
        price = parse_nonnegative_money(row.get("unit_price", ""))
        status = normalize_order_status(row.get("order_status", ""))
        amount = parse_nonnegative_money(str(Decimal(qty) * Decimal(price)), MAX_AMOUNT) if qty and price else ""

        if not qty:
            add_exc(row_num, key, row, "INVALID_QUANTITY", f"Invalid quantity={row.get('quantity', '')}", "retained_null_field")
        if not price:
            add_exc(row_num, key, row, "INVALID_UNIT_PRICE", f"Invalid unit_price={row.get('unit_price', '')}", "retained_null_field")
        if not order_date or not status:
            add_exc(row_num, key, row, "INVALID_ORDER_DATE_OR_STATUS", "Missing/invalid date or status", "quarantined")
            continue

        orders.append(
            dict(
                zip(
                    UNIFIED_ORDER_FIELDS,
                    [order_id, "website", key, cust_id, prod_id, order_date, qty, price, amount, status],
                )
            )
        )

    return orders, exceptions


if __name__ == "__main__":
    mapped_orders, exc = map_website_orders(DEFAULT_ROOT)
    print(f"Mapped website orders: {len(mapped_orders)} | exceptions: {len(exc)}")
