"""Member 2: Product mapping using product master and product_id_crosswalk.csv."""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.integration import DEFAULT_ROOT, read_csv_rows, write_csv_rows


@dataclass
class ProductMatcher:
    """Deterministic product ID resolver for website and mobile channels."""

    website_to_canonical: dict[str, str]
    mobile_to_canonical: dict[str, str]
    valid_product_ids: set[str]
    mapping_rows: list[dict[str, str]]

    def resolve_website_product(self, raw_product_id: str) -> tuple[str, str]:
        """Resolve website product_id through crosswalk + product master validation."""
        pid = str(raw_product_id or "").strip()
        if not pid:
            return "", "MISSING_PRODUCT_ID"
        canonical = self.website_to_canonical.get(pid, "")
        if canonical and canonical in self.valid_product_ids:
            return canonical, "website_crosswalk"
        return "", "UNMATCHED_PRODUCT"

    def resolve_mobile_item(self, raw_item_code: str) -> tuple[str, str]:
        """Resolve mobile item_code through product_id_crosswalk.csv + product master."""
        code = str(raw_item_code or "").strip()
        if not code:
            return "", "MISSING_ITEM_CODE"
        canonical = self.mobile_to_canonical.get(code, "")
        if canonical and canonical in self.valid_product_ids:
            return canonical, "mobile_item_crosswalk"
        return "", "UNMATCHED_PRODUCT"


def build_product_matcher(root: Path = DEFAULT_ROOT) -> ProductMatcher:
    """Construct ProductMatcher from products.csv and product_id_crosswalk.csv."""
    raw_products = read_csv_rows(root / "data" / "raw" / "products.csv")
    crosswalk_rows = read_csv_rows(root / "data" / "reference" / "product_id_crosswalk.csv")

    products_by_id = {row["product_id"].strip(): row for row in raw_products if row["product_id"].strip()}
    valid_product_ids = set(products_by_id.keys())

    website_to_canonical: dict[str, str] = {}
    mobile_to_canonical: dict[str, str] = {}
    mapping_rows: list[dict[str, str]] = []

    for row in crosswalk_rows:
        pid = row["product_id"].strip()
        web_id = row["website_product_id"].strip()
        mob_code = row["mobile_item_code"].strip()
        if web_id and pid:
            website_to_canonical[web_id] = pid
        if mob_code and pid:
            mobile_to_canonical[mob_code] = pid
        master = products_by_id.get(pid, {})
        mapping_rows.append(
            {
                "canonical_product_id": pid,
                "website_product_id": web_id,
                "mobile_item_code": mob_code,
                "product_name": master.get("product_name", ""),
                "category": master.get("category", ""),
                "mapping_method": row.get("mapping_method", "").strip(),
                "in_product_master": str(pid in valid_product_ids).lower(),
            }
        )

    return ProductMatcher(
        website_to_canonical=website_to_canonical,
        mobile_to_canonical=mobile_to_canonical,
        valid_product_ids=valid_product_ids,
        mapping_rows=mapping_rows,
    )


def main(root: Path = DEFAULT_ROOT) -> list[dict[str, str]]:
    """Export product_mapping_output.csv."""
    matcher = build_product_matcher(root)
    out_path = root / "data" / "processed" / "product_mapping_output.csv"
    fields = [
        "canonical_product_id",
        "website_product_id",
        "mobile_item_code",
        "product_name",
        "category",
        "mapping_method",
        "in_product_master",
    ]
    write_csv_rows(out_path, fields, matcher.mapping_rows)
    print(f"Product mapping output written to {out_path} ({len(matcher.mapping_rows)} rows)")
    return matcher.mapping_rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Build product ID mapping output.")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    args = parser.parse_args()
    main(args.root.resolve())
