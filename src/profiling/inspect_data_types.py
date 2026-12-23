"""Inspect column schemas, inferred types, date patterns, and status values."""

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
    PLACEHOLDER_TOKENS,
    classify_date_format,
    load_raw_datasets,
)


def infer_semantic_type(dataset: str, col: str, series: pd.Series) -> str:
    """Infer target semantic type for a raw column."""
    if col.endswith("_id") or col in ("item_code", "order_reference"):
        return "identifier"
    if "date" in col:
        return "date"
    if "status" in col or col == "status":
        return "categorical_status"
    if "price" in col or "amount" in col:
        return "decimal_currency"
    if "quantity" in col:
        return "integer"
    if "mobile" in col:
        return "phone_number"
    if "email" in col:
        return "email"
    return "string"


def build_data_type_report(root: Path = DEFAULT_ROOT) -> pd.DataFrame:
    """Analyze every column across all six raw datasets."""
    datasets = load_raw_datasets(root)
    rows = []
    for name, df in datasets.items():
        for col in df.columns:
            raw_vals = df[col].astype(str)
            stripped = raw_vals.str.strip()
            non_empty = stripped[stripped != ""]
            valid_tokens = non_empty[~non_empty.str.lower().isin(PLACEHOLDER_TOKENS)]
            sem_type = infer_semantic_type(name, col, raw_vals)

            invalid_fmt = 0
            detected_patterns = []
            if sem_type == "date":
                fmts = valid_tokens.map(classify_date_format).dropna()
                detected_patterns = sorted(fmts.unique().tolist())
                invalid_fmt = int((fmts == "UNRECOGNIZED_DATE").sum())
            elif sem_type in ("decimal_currency", "integer"):
                for v in non_empty:
                    if v.lower() in PLACEHOLDER_TOKENS:
                        invalid_fmt += 1
                        continue
                    try:
                        num = float(v)
                        if num < 0 or (sem_type == "integer" and col in ("quantity", "item_quantity") and num <= 0):
                            invalid_fmt += 1
                        elif sem_type == "integer" and not num.is_integer():
                            invalid_fmt += 1
                    except ValueError:
                        invalid_fmt += 1
            elif sem_type == "categorical_status":
                detected_patterns = sorted(non_empty.unique().tolist())
            elif sem_type == "phone_number":
                detected_patterns = sorted(
                    {
                        "10_digit_plain" if v.isdigit() and len(v) == 10
                        else "prefixed_91" if "+91" in v
                        else "hyphenated" if "-" in v
                        else "other"
                        for v in valid_tokens
                    }
                )

            whitespace_issues = int((raw_vals != stripped).sum())
            samples = valid_tokens.head(3).tolist()
            rows.append(
                {
                    "dataset_name": name,
                    "column_name": col,
                    "raw_pandas_dtype": str(df[col].dtype),
                    "inferred_semantic_type": sem_type,
                    "total_rows": len(df),
                    "non_blank_count": int(len(non_empty)),
                    "unique_trimmed_count": int(non_empty.nunique()),
                    "invalid_or_placeholder_count": invalid_fmt,
                    "leading_trailing_whitespace_count": whitespace_issues,
                    "patterns_or_distinct_values": "|".join(detected_patterns),
                    "sample_values": "|".join(samples),
                }
            )
    return pd.DataFrame(rows)


def main(root: Path = DEFAULT_ROOT) -> pd.DataFrame:
    """Generate and save data_type_report.csv."""
    out_dir = root / "reports" / "profiling"
    out_dir.mkdir(parents=True, exist_ok=True)
    df = build_data_type_report(root)
    out_path = out_dir / "data_type_report.csv"
    df.to_csv(out_path, index=False)
    print(f"Data type report written to {out_path} ({len(df)} columns)")
    return df


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Inspect column data types and patterns.")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    args = parser.parse_args()
    main(args.root.resolve())
