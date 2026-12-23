"""Member 2: Consolidate website and mobile orders into unified processed outputs."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.integration import (
    DEFAULT_ROOT,
    UNIFIED_ORDER_FIELDS,
    read_csv_rows,
    resolve_order_reference,
    write_csv_rows,
)
from src.integration.map_customers import build_customer_matcher
from src.integration.map_mobile_orders import map_mobile_orders
from src.integration.map_products import build_product_matcher
from src.integration.map_website_orders import map_website_orders


def integrate_all_orders(root: Path = DEFAULT_ROOT) -> dict:
    """Run modular Member 2 integration and write unified_orders + mapping/exception artifacts."""
    out_dir = root / "data" / "processed"
    out_dir.mkdir(parents=True, exist_ok=True)

    customer_matcher = build_customer_matcher(root)
    product_matcher = build_product_matcher(root)

    web_orders, web_exc = map_website_orders(root, customer_matcher, product_matcher)
    mob_orders, mob_exc = map_mobile_orders(root, customer_matcher, product_matcher)

    unified_orders = web_orders + mob_orders
    order_ids = {r["order_id"] for r in unified_orders}
    exceptions = web_exc + mob_exc

    # Also inspect cross-file order_reference resolution in Payments & Deliveries for exception audit
    for src_name, key_col in (("payments.csv", "payment_id"), ("deliveries.csv", "delivery_id")):
        for row_num, row in enumerate(read_csv_rows(root / "data" / "raw" / src_name), start=2):
            ref = row.get("order_reference", "").strip()
            resolved = resolve_order_reference(ref)
            if not resolved or resolved not in order_ids:
                exceptions.append(
                    {
                        "source_file": src_name,
                        "source_row": str(row_num),
                        "source_system": "website" if ref.startswith("WEB") else ("mobile" if ref.startswith("MOB") else "unknown"),
                        "source_key": row.get(key_col, "").strip(),
                        "issue_code": "ORPHAN_ORDER_REFERENCE",
                        "detail": f"Unmatched order_reference={ref}",
                        "action": "retained_for_reconciliation",
                        "raw_record": json.dumps(row, ensure_ascii=False, sort_keys=True),
                    }
                )

    write_csv_rows(out_dir / "unified_orders.csv", UNIFIED_ORDER_FIELDS, unified_orders)
    write_csv_rows(
        out_dir / "customer_mapping_output.csv",
        [
            "source_customer_id",
            "canonical_customer_id",
            "customer_name_raw",
            "normalized_mobile",
            "normalized_email",
            "match_rule",
            "confidence",
            "is_alias_merged",
            "mapping_status",
        ],
        customer_matcher.mapping_rows,
    )
    write_csv_rows(
        out_dir / "product_mapping_output.csv",
        [
            "canonical_product_id",
            "website_product_id",
            "mobile_item_code",
            "product_name",
            "category",
            "mapping_method",
            "in_product_master",
        ],
        product_matcher.mapping_rows,
    )
    write_csv_rows(
        out_dir / "integration_exceptions.csv",
        [
            "source_file",
            "source_row",
            "source_system",
            "source_key",
            "issue_code",
            "detail",
            "action",
            "raw_record",
        ],
        exceptions,
    )

    print(
        f"Integration complete: {len(unified_orders)} unified orders "
        f"(website={len(web_orders)}, mobile={len(mob_orders)}), "
        f"{len(exceptions)} logged integration exceptions."
    )
    return {
        "unified_orders": unified_orders,
        "customer_mapping": customer_matcher.mapping_rows,
        "product_mapping": product_matcher.mapping_rows,
        "exceptions": exceptions,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Integrate website and mobile orders.")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    args = parser.parse_args()
    integrate_all_orders(args.root.resolve())
