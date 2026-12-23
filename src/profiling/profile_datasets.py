"""Load and profile all six ShopSphere raw datasets without altering source files."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

import pandas as pd

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.profiling import BUSINESS_KEYS, DEFAULT_ROOT, RAW_DATASETS, REFERENCE_DATASETS

PLACEHOLDER_TOKENS = {"", "n/a", "na", "null", "none", "nan", "-"}
DATE_FORMATS = (
    ("%Y-%m-%d", "YYYY-MM-DD"),
    ("%d/%m/%Y", "DD/MM/YYYY"),
    ("%d-%m-%Y", "DD-MM-YYYY"),
    ("%d-%b-%Y", "DD-Mon-YYYY"),
)


def normalize_mobile_digits(value: str) -> str:
    """Extract last 10 numeric digits when at least 10 digits exist."""
    digits = re.sub(r"\D", "", str(value or ""))
    return digits[-10:] if len(digits) >= 10 else ""


def classify_date_format(value: str) -> str | None:
    """Identify which supported date format matches a non-empty value."""
    from datetime import datetime

    text = str(value or "").strip()
    if not text:
        return None
    for fmt, label in DATE_FORMATS:
        try:
            datetime.strptime(text, fmt)
            return label
        except ValueError:
            continue
    return "UNRECOGNIZED_DATE"


def parse_date_safe(value: str):
    """Parse a date string using supported project formats."""
    from datetime import datetime

    text = str(value or "").strip()
    if not text:
        return None
    for fmt, _ in DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


def load_raw_datasets(root: Path = DEFAULT_ROOT) -> dict[str, pd.DataFrame]:
    """Load all six raw CSV datasets strictly as strings to preserve exact formats."""
    raw_dir = root / "data" / "raw"
    datasets: dict[str, pd.DataFrame] = {}
    for name in RAW_DATASETS:
        path = raw_dir / f"{name}.csv"
        if not path.exists():
            raise FileNotFoundError(f"Missing required raw dataset: {path}")
        datasets[name] = pd.read_csv(path, dtype=str, keep_default_na=False)
    return datasets


def load_reference_datasets(root: Path = DEFAULT_ROOT) -> dict[str, pd.DataFrame]:
    """Load all four reference datasets strictly as strings."""
    ref_dir = root / "data" / "reference"
    refs: dict[str, pd.DataFrame] = {}
    for name in REFERENCE_DATASETS:
        path = ref_dir / f"{name}.csv"
        if not path.exists():
            raise FileNotFoundError(f"Missing required reference dataset: {path}")
        refs[name] = pd.read_csv(path, dtype=str, keep_default_na=False)
    return refs


def verify_manifest(root: Path = DEFAULT_ROOT) -> dict[str, dict]:
    """Verify raw and reference CSV row counts and SHA-256 checksums against MANIFEST.json."""
    manifest_path = root / "data" / "MANIFEST.json"
    if not manifest_path.exists():
        raise FileNotFoundError(f"Missing manifest file: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    results: dict[str, dict] = {}
    for entry in manifest.get("files", []):
        rel = entry["file"]
        path = root / rel
        actual_hash = hashlib.sha256(path.read_bytes()).hexdigest()
        actual_rows = len(pd.read_csv(path, dtype=str, keep_default_na=False))
        results[rel] = {
            "expected_rows": entry["rows"],
            "actual_rows": actual_rows,
            "rows_match": actual_rows == entry["rows"],
            "expected_sha256": entry["sha256"],
            "actual_sha256": actual_hash,
            "sha256_match": actual_hash == entry["sha256"],
        }
    return results


def count_invalid_values(name: str, df: pd.DataFrame) -> int:
    """Count domain-level invalid values in a raw dataframe (non-blank placeholders, negatives, bad dates)."""
    invalid = 0
    for col in df.columns:
        for val in df[col]:
            stripped = str(val).strip()
            if stripped != "" and stripped.lower() in PLACEHOLDER_TOKENS:
                invalid += 1
    numeric_nonneg_cols = {
        "website_orders": ("quantity", "unit_price"),
        "mobile_orders": ("item_quantity", "selling_price"),
        "products": ("unit_price", "stock_quantity"),
        "payments": ("payment_amount",),
    }
    for col in numeric_nonneg_cols.get(name, ()):
        if col in df.columns:
            for val in df[col]:
                stripped = str(val).strip()
                if stripped == "" or stripped.lower() in PLACEHOLDER_TOKENS:
                    continue
                try:
                    num = float(stripped)
                    if num < 0 or (col in ("quantity", "item_quantity") and num <= 0):
                        invalid += 1
                except ValueError:
                    invalid += 1
    if name == "deliveries" and {"dispatch_date", "delivery_date"}.issubset(df.columns):
        for _, row in df.iterrows():
            d1 = parse_date_safe(row["dispatch_date"])
            d2 = parse_date_safe(row["delivery_date"])
            if d1 and d2 and d2 < d1:
                invalid += 1
    return invalid


def build_dataset_profile(root: Path = DEFAULT_ROOT) -> pd.DataFrame:
    """Build dataset-level summary metrics across all six raw datasets."""
    datasets = load_raw_datasets(root)
    manifest = verify_manifest(root)
    rows = []
    for name, df in datasets.items():
        bkey = BUSINESS_KEYS[name]
        exact_dups = int(df.duplicated(keep="first").sum())
        key_dups = int(df[bkey].str.strip().duplicated(keep="first").sum())
        missing_cells = int((df.apply(lambda s: s.str.strip() == "")).sum().sum())
        invalid_vals = count_invalid_values(name, df)
        rel_path = f"data/raw/{name}.csv"
        m_info = manifest.get(rel_path, {})
        rows.append(
            {
                "dataset_name": name,
                "file_path": rel_path,
                "record_count": len(df),
                "manifest_expected_rows": m_info.get("expected_rows", len(df)),
                "column_count": len(df.columns),
                "columns": "|".join(df.columns),
                "business_key": bkey,
                "exact_duplicate_rows": exact_dups,
                "duplicate_business_keys": key_dups,
                "missing_blank_cells": missing_cells,
                "invalid_value_anomalies": invalid_vals,
                "sha256_verified": bool(m_info.get("sha256_match", False)),
            }
        )
    return pd.DataFrame(rows)


def main(root: Path = DEFAULT_ROOT) -> pd.DataFrame:
    """Generate and save dataset_profile.csv."""
    out_dir = root / "reports" / "profiling"
    out_dir.mkdir(parents=True, exist_ok=True)
    df = build_dataset_profile(root)
    out_path = out_dir / "dataset_profile.csv"
    df.to_csv(out_path, index=False)
    print(f"Dataset profile written to {out_path} ({len(df)} datasets)")
    return df


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Profile all six ShopSphere raw datasets.")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    args = parser.parse_args()
    main(args.root.resolve())
