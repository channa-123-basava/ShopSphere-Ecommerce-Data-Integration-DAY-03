"""Unit and acceptance tests for Member 1 source data profiling."""

from __future__ import annotations

from pathlib import Path
import pandas as pd

from src.profiling.generate_profile_report import generate_all_reports
from src.profiling.profile_datasets import verify_manifest

ROOT = Path(__file__).resolve().parents[1]


def test_profiling_generates_all_required_reports():
    reports = generate_all_reports(ROOT)
    out_dir = ROOT / "reports" / "profiling"

    expected_files = [
        "dataset_profile.csv",
        "missing_values_report.csv",
        "duplicate_records_report.csv",
        "data_type_report.csv",
        "source_comparison_report.csv",
        "profiling_summary.txt",
    ]
    for fname in expected_files:
        assert (out_dir / fname).exists(), f"Missing profiling output: {fname}"

    ds = reports["dataset_profile"].set_index("dataset_name")
    assert ds.loc["website_orders", "record_count"] == 41
    assert ds.loc["mobile_orders", "record_count"] == 31
    assert ds.loc["customers", "record_count"] == 26
    assert ds.loc["products", "record_count"] == 12
    assert ds.loc["payments", "record_count"] == 70
    assert ds.loc["deliveries", "record_count"] == 69
    assert bool(ds["sha256_verified"].all())

    dups = reports["duplicate_records_report"]
    exact_keys = set(dups[dups["duplicate_type"] == "EXACT_ROW_DUPLICATE"]["key_value"])
    assert {"WEB1005", "MOB2005", "PAY0005"}.issubset(exact_keys)
    assert any(dups["duplicate_type"] == "SHARED_NORMALIZED_MOBILE_ALIAS")

    missing = reports["missing_values_report"]
    assert len(missing) > 0
    flagged = missing[missing["total_missing_or_invalid"] > 0]
    assert set(flagged["dataset_name"]).issuperset(
        {"customers", "products", "website_orders", "mobile_orders", "payments", "deliveries"}
    )


def test_raw_manifest_immutable():
    manifest = verify_manifest(ROOT)
    assert all(v["sha256_match"] and v["rows_match"] for v in manifest.values())
