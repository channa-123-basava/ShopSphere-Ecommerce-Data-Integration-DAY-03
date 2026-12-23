"""Compare website and mobile order structures, business keys, customer/product IDs, and orphan references."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.profiling import DEFAULT_ROOT
from src.profiling.profile_datasets import (
    load_raw_datasets,
    load_reference_datasets,
    normalize_mobile_digits,
)


def build_source_comparison_report(root: Path = DEFAULT_ROOT) -> pd.DataFrame:
    """Compare website_orders.csv and mobile_orders.csv schemas, keys, and cross-dataset linkage."""
    raw = load_raw_datasets(root)
    refs = load_reference_datasets(root)

    web = raw["website_orders"]
    mob = raw["mobile_orders"]
    cust = raw["customers"]
    prod = raw["products"]
    pay = raw["payments"]
    delv = raw["deliveries"]
    cust_xw = refs["customer_identity_crosswalk"]
    prod_xw = refs["product_id_crosswalk"]

    valid_cust_ids = set(cust["customer_id"].str.strip()) | set(cust_xw["customer_id"].str.strip())
    valid_cust_mobiles = {
        normalize_mobile_digits(v) for v in cust["mobile_number"] if normalize_mobile_digits(v)
    }
    valid_prod_ids = set(prod["product_id"].str.strip())
    valid_mob_items = set(prod_xw["mobile_item_code"].str.strip())

    web_unmatched_cust = sorted(
        {v.strip() for v in web["customer_id"] if v.strip() not in valid_cust_ids}
    )
    mob_unmatched_cust = sorted(
        {
            v.strip()
            for v in mob["customer_mobile"]
            if normalize_mobile_digits(v) not in valid_cust_mobiles
        }
    )
    web_unmatched_prod = sorted(
        {v.strip() for v in web["product_id"] if v.strip() not in valid_prod_ids}
    )
    mob_unmatched_prod = sorted(
        {v.strip() for v in mob["item_code"] if v.strip() not in valid_mob_items}
    )

    all_source_order_refs = set(web["website_order_id"].str.strip()) | set(
        mob["mobile_order_id"].str.strip()
    )
    pay_refs = set(pay["order_reference"].str.strip())
    delv_refs = set(delv["order_reference"].str.strip())

    orphan_pay_refs = sorted(pay_refs - all_source_order_refs)
    orphan_delv_refs = sorted(delv_refs - all_source_order_refs)
    orders_missing_pay = sorted(all_source_order_refs - pay_refs)
    orders_missing_delv = sorted(all_source_order_refs - delv_refs)

    comparisons = [
        {
            "dimension": "record_count_raw",
            "website_orders_value": str(len(web)),
            "mobile_orders_value": str(len(mob)),
            "integration_note": "Website has 41 raw rows (40 unique); Mobile has 31 raw rows (30 unique)",
        },
        {
            "dimension": "order_identifier_column",
            "website_orders_value": "website_order_id (WEB1001..WEB1040)",
            "mobile_orders_value": "mobile_order_id (MOB2001..MOB2030)",
            "integration_note": "Map to canonical order_id = WEB-<id> / MOB-<id> + source_system",
        },
        {
            "dimension": "customer_key_column",
            "website_orders_value": "customer_id (direct ID + C026 alias)",
            "mobile_orders_value": "customer_mobile (plain, hyphenated, +91 prefixed)",
            "integration_note": "Website uses customer_identity_crosswalk.csv; Mobile requires last-10-digit unique match",
        },
        {
            "dimension": "product_key_column",
            "website_orders_value": "product_id (PROD101..PROD112)",
            "mobile_orders_value": "item_code (ITEM501..ITEM512)",
            "integration_note": "Mobile item_code maps via product_id_crosswalk.csv to PRODxxx",
        },
        {
            "dimension": "date_column_and_formats",
            "website_orders_value": "order_date (DD/MM/YYYY, DD-Mon-YYYY, DD-MM-YYYY, YYYY-MM-DD)",
            "mobile_orders_value": "purchase_date (DD/MM/YYYY, DD-Mon-YYYY, DD-MM-YYYY, YYYY-MM-DD)",
            "integration_note": "Day-first parsing required for slash/dash numeric dates -> ISO YYYY-MM-DD",
        },
        {
            "dimension": "quantity_column",
            "website_orders_value": "quantity (int 1..3)",
            "mobile_orders_value": "item_quantity (int 1..4)",
            "integration_note": "Rename both to canonical quantity",
        },
        {
            "dimension": "price_column_and_anomalies",
            "website_orders_value": "unit_price (contains N/A on WEB1022)",
            "mobile_orders_value": "selling_price (contains -50.00 on MOB2019)",
            "integration_note": "Rename to unit_price; reject N/A and negative prices -> NULL + quarantine",
        },
        {
            "dimension": "status_column_and_variants",
            "website_orders_value": "order_status (" + "|".join(sorted(web["order_status"].unique())) + ")",
            "mobile_orders_value": "status (" + "|".join(sorted(mob["status"].unique())) + ")",
            "integration_note": "Normalize case + map 'IN TRANSIT'->shipped, 'Canceled'->cancelled",
        },
        {
            "dimension": "unmatched_customer_references",
            "website_orders_value": "|".join(web_unmatched_cust) or "NONE",
            "mobile_orders_value": "|".join(mob_unmatched_cust) or "NONE",
            "integration_note": "Flag unmatched customers (C999, 9999999999); never guess or fuzzy merge",
        },
        {
            "dimension": "unmatched_product_references",
            "website_orders_value": "|".join(web_unmatched_prod) or "NONE",
            "mobile_orders_value": "|".join(mob_unmatched_prod) or "NONE",
            "integration_note": "Flag unmatched products (PROD999, ITEM999); never invent products",
        },
        {
            "dimension": "cross_dataset_payment_coverage",
            "website_orders_value": f"missing_payment={','.join(r for r in orders_missing_pay if r.startswith('WEB'))}",
            "mobile_orders_value": f"missing_payment={','.join(r for r in orders_missing_pay if r.startswith('MOB'))}",
            "integration_note": f"Orphan payment order_references={','.join(orphan_pay_refs) or 'NONE'}",
        },
        {
            "dimension": "cross_dataset_delivery_coverage",
            "website_orders_value": f"missing_delivery={','.join(r for r in orders_missing_delv if r.startswith('WEB'))}",
            "mobile_orders_value": f"missing_delivery={','.join(r for r in orders_missing_delv if r.startswith('MOB'))}",
            "integration_note": f"Orphan delivery order_references={','.join(orphan_delv_refs) or 'NONE'}",
        },
    ]
    return pd.DataFrame(comparisons)


def main(root: Path = DEFAULT_ROOT) -> pd.DataFrame:
    """Generate and save source_comparison_report.csv."""
    out_dir = root / "reports" / "profiling"
    out_dir.mkdir(parents=True, exist_ok=True)
    df = build_source_comparison_report(root)
    out_path = out_dir / "source_comparison_report.csv"
    df.to_csv(out_path, index=False)
    print(f"Source comparison report written to {out_path} ({len(df)} dimensions)")
    return df


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compare website and mobile order schemas and keys.")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    args = parser.parse_args()
    main(args.root.resolve())
