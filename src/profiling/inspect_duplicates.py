"""Detect exact duplicates, duplicate business keys, and customer identity collision candidates."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.profiling import BUSINESS_KEYS, DEFAULT_ROOT
from src.profiling.profile_datasets import load_raw_datasets, normalize_mobile_digits


def build_duplicate_records_report(root: Path = DEFAULT_ROOT) -> pd.DataFrame:
    """Inspect exact row duplicates, business-key duplicates, and customer mobile/name overlaps."""
    datasets = load_raw_datasets(root)
    findings = []

    for name, df in datasets.items():
        bkey = BUSINESS_KEYS[name]
        # 1. Exact duplicate rows
        dup_mask = df.duplicated(keep=False)
        if dup_mask.any():
            grouped = df[dup_mask].groupby(bkey, sort=False)
            for key_val, grp in grouped:
                excel_rows = [str(idx + 2) for idx in grp.index]
                findings.append(
                    {
                        "dataset_name": name,
                        "duplicate_type": "EXACT_ROW_DUPLICATE",
                        "key_column": bkey,
                        "key_value": key_val,
                        "occurrence_count": len(grp),
                        "affected_csv_rows": "|".join(excel_rows),
                        "is_conflicting": False,
                        "recommended_action": "Deduplicate exact duplicate row in downstream cleaning",
                    }
                )

        # 2. Conflicting duplicates sharing same business key
        key_counts = df[bkey].str.strip().value_counts()
        for key_val, cnt in key_counts.items():
            if cnt <= 1:
                continue
            subset = df[df[bkey].str.strip() == key_val]
            distinct_rows = subset.drop_duplicates()
            if len(distinct_rows) > 1:
                excel_rows = [str(idx + 2) for idx in subset.index]
                findings.append(
                    {
                        "dataset_name": name,
                        "duplicate_type": "CONFLICTING_BUSINESS_KEY",
                        "key_column": bkey,
                        "key_value": key_val,
                        "occurrence_count": int(cnt),
                        "affected_csv_rows": "|".join(excel_rows),
                        "is_conflicting": True,
                        "recommended_action": "Quarantine conflicting duplicate key for manual review",
                    }
                )

    # 3. Customer identity matching issues (normalized mobile & name overlaps)
    customers = datasets["customers"].copy()
    customers["norm_mobile"] = customers["mobile_number"].map(normalize_mobile_digits)
    customers["norm_name"] = customers["customer_name"].str.strip().str.lower().str.replace(r"\s+", " ", regex=True)

    for mobile_val, grp in customers[customers["norm_mobile"] != ""].groupby("norm_mobile"):
        if len(grp) > 1:
            ids = grp["customer_id"].str.strip().tolist()
            excel_rows = [str(idx + 2) for idx in grp.index]
            findings.append(
                {
                    "dataset_name": "customers",
                    "duplicate_type": "SHARED_NORMALIZED_MOBILE_ALIAS",
                    "key_column": "mobile_number(last10)",
                    "key_value": f"{mobile_val} ({','.join(ids)})",
                    "occurrence_count": len(grp),
                    "affected_csv_rows": "|".join(excel_rows),
                    "is_conflicting": True,
                    "recommended_action": "Resolve via approved customer_identity_crosswalk.csv (C026 -> C003)",
                }
            )

    for name_val, grp in customers[customers["norm_name"] != ""].groupby("norm_name"):
        if len(grp) > 1:
            ids = grp["customer_id"].str.strip().tolist()
            excel_rows = [str(idx + 2) for idx in grp.index]
            findings.append(
                {
                    "dataset_name": "customers",
                    "duplicate_type": "SHARED_CUSTOMER_NAME",
                    "key_column": "customer_name",
                    "key_value": f"{name_val} ({','.join(ids)})",
                    "occurrence_count": len(grp),
                    "affected_csv_rows": "|".join(excel_rows),
                    "is_conflicting": True,
                    "recommended_action": "Never merge by name alone; use crosswalk + verified mobile",
                }
            )

    return pd.DataFrame(findings)


def main(root: Path = DEFAULT_ROOT) -> pd.DataFrame:
    """Generate and save duplicate_records_report.csv."""
    out_dir = root / "reports" / "profiling"
    out_dir.mkdir(parents=True, exist_ok=True)
    df = build_duplicate_records_report(root)
    out_path = out_dir / "duplicate_records_report.csv"
    df.to_csv(out_path, index=False)
    print(f"Duplicate records report written to {out_path} ({len(df)} findings)")
    return df


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Inspect duplicate rows and key collisions.")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    args = parser.parse_args()
    main(args.root.resolve())
