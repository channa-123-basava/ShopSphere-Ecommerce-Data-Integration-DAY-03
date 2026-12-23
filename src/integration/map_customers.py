"""Member 2: Customer identity mapping using crosswalk and unique normalized mobile fallback."""

from __future__ import annotations

import argparse
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.integration import DEFAULT_ROOT, normalize_mobile, read_csv_rows, write_csv_rows


@dataclass
class CustomerMatcher:
    """Deterministic customer identity resolver (never matches on name alone)."""

    id_to_canonical: dict[str, str]
    canonical_ids: set[str]
    mobile_to_candidates: dict[str, set[str]]
    mapping_rows: list[dict[str, str]]

    def resolve_website_customer(self, raw_customer_id: str) -> tuple[str, str]:
        """Resolve website customer_id using approved identity crosswalk."""
        cid = str(raw_customer_id or "").strip()
        if not cid:
            return "", "MISSING_CUSTOMER_ID"
        canonical = self.id_to_canonical.get(cid, "")
        if canonical and canonical in self.canonical_ids:
            rule = "crosswalk_alias" if cid != canonical else "crosswalk_direct"
            return canonical, rule
        return "", "UNMATCHED_CUSTOMER"

    def resolve_mobile_customer(self, raw_mobile: str) -> tuple[str, str]:
        """Resolve mobile customer using normalized 10-digit mobile ONLY when unique."""
        norm = normalize_mobile(raw_mobile)
        if not norm:
            return "", "INVALID_OR_MISSING_MOBILE"
        candidates = self.mobile_to_candidates.get(norm, set())
        if len(candidates) == 1:
            return next(iter(candidates)), "unique_normalized_mobile"
        if len(candidates) > 1:
            return "", "AMBIGUOUS_MOBILE_MATCH"
        return "", "UNMATCHED_CUSTOMER"


def build_customer_matcher(root: Path = DEFAULT_ROOT) -> CustomerMatcher:
    """Construct CustomerMatcher from customers.csv and customer_identity_crosswalk.csv."""
    raw_customers = read_csv_rows(root / "data" / "raw" / "customers.csv")
    crosswalk_rows = read_csv_rows(root / "data" / "reference" / "customer_identity_crosswalk.csv")

    id_to_canonical: dict[str, str] = {}
    rule_by_id: dict[str, tuple[str, str]] = {}
    for row in crosswalk_rows:
        src_id = row["customer_id"].strip()
        can_id = row["canonical_customer_id"].strip()
        if src_id and can_id:
            id_to_canonical[src_id] = can_id
            rule_by_id[src_id] = (row.get("match_rule", "").strip(), row.get("confidence", "").strip())

    canonical_ids = {
        row["customer_id"].strip()
        for row in raw_customers
        if id_to_canonical.get(row["customer_id"].strip()) == row["customer_id"].strip()
        and row["customer_name"].strip()
    }

    mobile_to_candidates: dict[str, set[str]] = defaultdict(set)
    mapping_rows: list[dict[str, str]] = []
    for row in raw_customers:
        src_id = row["customer_id"].strip()
        canonical = id_to_canonical.get(src_id, "")
        norm_mob = normalize_mobile(row.get("mobile_number", ""))
        if canonical in canonical_ids and norm_mob:
            mobile_to_candidates[norm_mob].add(canonical)
        match_rule, confidence = rule_by_id.get(src_id, ("unmapped", "0.00"))
        mapping_rows.append(
            {
                "source_customer_id": src_id,
                "canonical_customer_id": canonical,
                "customer_name_raw": row.get("customer_name", "").strip(),
                "normalized_mobile": norm_mob,
                "normalized_email": row.get("email", "").strip().lower(),
                "match_rule": match_rule,
                "confidence": confidence,
                "is_alias_merged": str(bool(canonical and src_id != canonical)).lower(),
                "mapping_status": "matched" if canonical in canonical_ids else "unresolved",
            }
        )

    return CustomerMatcher(
        id_to_canonical=id_to_canonical,
        canonical_ids=canonical_ids,
        mobile_to_candidates=dict(mobile_to_candidates),
        mapping_rows=mapping_rows,
    )


def main(root: Path = DEFAULT_ROOT) -> list[dict[str, str]]:
    """Export customer_mapping_output.csv."""
    matcher = build_customer_matcher(root)
    out_path = root / "data" / "processed" / "customer_mapping_output.csv"
    fields = [
        "source_customer_id",
        "canonical_customer_id",
        "customer_name_raw",
        "normalized_mobile",
        "normalized_email",
        "match_rule",
        "confidence",
        "is_alias_merged",
        "mapping_status",
    ]
    write_csv_rows(out_path, fields, matcher.mapping_rows)
    print(f"Customer mapping output written to {out_path} ({len(matcher.mapping_rows)} rows)")
    return matcher.mapping_rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Build customer identity mapping output.")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    args = parser.parse_args()
    main(args.root.resolve())
