"""Inspect missing values, placeholder tokens, and invalid field values across all raw datasets."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.profiling import BUSINESS_KEYS, DEFAULT_ROOT
from src.profiling.profile_datasets import PLACEHOLDER_TOKENS, load_raw_datasets, parse_date_safe


def build_missing_values_report(root: Path = DEFAULT_ROOT) -> pd.DataFrame:
    """Detect blank values, N/A placeholders, negative monetary anomalies, and date chronology anomalies."""
    datasets = load_raw_datasets(root)
    rows = []
    for name, df in datasets.items():
        bkey = BUSINESS_KEYS[name]
        total = len(df)
        for col in df.columns:
            vals = df[col].astype(str)
            stripped = vals.str.strip()
            blank_mask = stripped == ""
            placeholder_mask = (~blank_mask) & stripped.str.lower().isin(PLACEHOLDER_TOKENS)

            invalid_domain_mask = pd.Series(False, index=df.index)
            anomaly_notes = []

            if col in ("unit_price", "selling_price", "payment_amount", "stock_quantity", "quantity", "item_quantity"):
                for idx, val in stripped.items():
                    if blank_mask.loc[idx] or placeholder_mask.loc[idx]:
                        continue
                    try:
                        num = float(val)
                        if num < 0 or (col in ("quantity", "item_quantity") and num <= 0):
                            invalid_domain_mask.loc[idx] = True
                            anomaly_notes.append(f"{df.loc[idx, bkey]}={val}")
                    except ValueError:
                        invalid_domain_mask.loc[idx] = True
                        anomaly_notes.append(f"{df.loc[idx, bkey]}={val}")

            if name == "deliveries" and col == "delivery_date":
                for idx, val in stripped.items():
                    d_disp = parse_date_safe(df.loc[idx, "dispatch_date"])
                    d_delv = parse_date_safe(val)
                    if d_disp and d_delv and d_delv < d_disp:
                        invalid_domain_mask.loc[idx] = True
                        anomaly_notes.append(f"{df.loc[idx, bkey]}({val}<{df.loc[idx, 'dispatch_date']})")

            blank_count = int(blank_mask.sum())
            placeholder_count = int(placeholder_mask.sum())
            domain_invalid_count = int(invalid_domain_mask.sum())
            total_issue_count = blank_count + placeholder_count + domain_invalid_count
            if placeholder_count > 0:
                for idx in stripped[placeholder_mask].index:
                    anomaly_notes.append(f"{df.loc[idx, bkey]}={stripped.loc[idx]}")
            if blank_count > 0:
                for idx in stripped[blank_mask].index[:5]:
                    anomaly_notes.append(f"{df.loc[idx, bkey]}=<BLANK>")

            rows.append(
                {
                    "dataset_name": name,
                    "column_name": col,
                    "total_rows": total,
                    "blank_missing_count": blank_count,
                    "placeholder_na_count": placeholder_count,
                    "domain_invalid_count": domain_invalid_count,
                    "total_missing_or_invalid": total_issue_count,
                    "missing_or_invalid_pct": round((total_issue_count / total) * 100, 2) if total else 0.0,
                    "sample_affected_keys": "|".join(anomaly_notes[:10]),
                }
            )
    return pd.DataFrame(rows)


def main(root: Path = DEFAULT_ROOT) -> pd.DataFrame:
    """Generate and save missing_values_report.csv."""
    out_dir = root / "reports" / "profiling"
    out_dir.mkdir(parents=True, exist_ok=True)
    df = build_missing_values_report(root)
    out_path = out_dir / "missing_values_report.csv"
    df.to_csv(out_path, index=False)
    flagged = df[df["total_missing_or_invalid"] > 0]
    print(f"Missing values report written to {out_path} ({len(flagged)} columns with gaps/anomalies)")
    return df


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Inspect missing and invalid values across datasets.")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    args = parser.parse_args()
    main(args.root.resolve())
