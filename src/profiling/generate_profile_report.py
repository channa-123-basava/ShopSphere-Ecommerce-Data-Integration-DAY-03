"""Orchestrate Member 1 profiling scripts and produce consolidated profiling reports."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.profiling import DEFAULT_ROOT
from src.profiling.compare_source_orders import build_source_comparison_report
from src.profiling.inspect_data_types import build_data_type_report
from src.profiling.inspect_duplicates import build_duplicate_records_report
from src.profiling.inspect_missing_values import build_missing_values_report
from src.profiling.profile_datasets import build_dataset_profile, verify_manifest


def generate_all_reports(root: Path = DEFAULT_ROOT) -> dict:
    """Execute all Member 1 profiling checks and write CSV, TXT, and Markdown reports."""
    out_dir = root / "reports" / "profiling"
    out_dir.mkdir(parents=True, exist_ok=True)
    docs_dir = root / "docs"
    docs_dir.mkdir(parents=True, exist_ok=True)

    before_manifest = verify_manifest(root)
    assert all(v["sha256_match"] and v["rows_match"] for v in before_manifest.values()), (
        "Raw/reference dataset manifest check failed before profiling."
    )

    dataset_df = build_dataset_profile(root)
    types_df = build_data_type_report(root)
    missing_df = build_missing_values_report(root)
    dups_df = build_duplicate_records_report(root)
    comp_df = build_source_comparison_report(root)

    dataset_df.to_csv(out_dir / "dataset_profile.csv", index=False)
    types_df.to_csv(out_dir / "data_type_report.csv", index=False)
    missing_df.to_csv(out_dir / "missing_values_report.csv", index=False)
    dups_df.to_csv(out_dir / "duplicate_records_report.csv", index=False)
    comp_df.to_csv(out_dir / "source_comparison_report.csv", index=False)

    after_manifest = verify_manifest(root)
    assert before_manifest == after_manifest, "Raw/reference files were modified during profiling!"

    summary_lines = [
        "================================================================================",
        "SHOPSPHERE E-COMMERCE DATA INTEGRATION - MEMBER 1 SOURCE DATA PROFILING SUMMARY",
        "================================================================================",
        f"Manifest Check: PASS ({len(before_manifest)} raw/reference files verified immutable)",
        "",
        "1. DATASET RECORD COUNTS & OVERVIEW",
        "--------------------------------------------------------------------------------",
    ]
    for _, r in dataset_df.iterrows():
        summary_lines.append(
            f"- {r['dataset_name']:16s} | rows={r['record_count']:3d} | cols={r['column_count']:2d} "
            f"| exact_dups={r['exact_duplicate_rows']} | blank_cells={r['missing_blank_cells']} "
            f"| invalid_vals={r['invalid_value_anomalies']} | key={r['business_key']}"
        )

    summary_lines.extend(
        [
            "",
            "2. MISSING VALUES & INVALID FIELD ANOMALIES",
            "--------------------------------------------------------------------------------",
        ]
    )
    flagged_missing = missing_df[missing_df["total_missing_or_invalid"] > 0]
    for _, r in flagged_missing.iterrows():
        summary_lines.append(
            f"- {r['dataset_name']}.{r['column_name']}: blank={r['blank_missing_count']}, "
            f"placeholder={r['placeholder_na_count']}, domain_invalid={r['domain_invalid_count']} "
            f"({r['sample_affected_keys']})"
        )

    summary_lines.extend(
        [
            "",
            "3. DUPLICATE RECORDS & CUSTOMER IDENTITY COLLISIONS",
            "--------------------------------------------------------------------------------",
        ]
    )
    for _, r in dups_df.iterrows():
        summary_lines.append(
            f"- [{r['duplicate_type']}] {r['dataset_name']}: key={r['key_value']} "
            f"rows={r['affected_csv_rows']} -> {r['recommended_action']}"
        )

    summary_lines.extend(
        [
            "",
            "4. WEBSITE VS MOBILE ORDER COMPARISON & CROSS-DATASET KEYS",
            "--------------------------------------------------------------------------------",
        ]
    )
    for _, r in comp_df.iterrows():
        summary_lines.append(
            f"- {r['dimension']}: WEB=[{r['website_orders_value']}] | MOB=[{r['mobile_orders_value']}] "
            f"=> {r['integration_note']}"
        )

    summary_lines.extend(
        [
            "",
            "5. KEY RISKS HANDED OVER TO MEMBERS 2, 3, AND 4",
            "--------------------------------------------------------------------------------",
            "- Website uses product_id (PROD101-112) & customer_id (C001-C026, C999); Mobile uses item_code (ITEM501-512) & customer_mobile.",
            "- C026 ('  ISHAAN PATEL ') shares normalized mobile 9876510003 with C003; resolve strictly via customer_identity_crosswalk.csv.",
            "- Unknown references C999, 9999999999, PROD999, ITEM999, WEB9999, MOB2999 must never be guessed or silently dropped.",
            "- Numeric/date anomalies: WEB1022 unit_price='N/A', PROD112 stock_quantity='N/A', MOB2019 selling_price='-50.00', PAY0053 payment_amount='-120.00', DEL0056 delivery_date < dispatch_date.",
            "- Mixed date formats (YYYY-MM-DD, DD/MM/YYYY, DD-MM-YYYY, DD-Mon-YYYY) require explicit day-first parsing.",
            "- Mixed status variants ('Canceled', 'IN TRANSIT', 'SUCCESS', 'successful ') require canonical mapping.",
        ]
    )

    summary_text = "\n".join(summary_lines) + "\n"
    (out_dir / "profiling_summary.txt").write_text(summary_text, encoding="utf-8")

    # Markdown profiling report for team handoff
    md_lines = [
        "# ShopSphere Source Data Profiling Report (Member 1)",
        "",
        "## Reproducible Execution",
        "```bash",
        "python src/profiling/generate_profile_report.py",
        "```",
        "",
        "## Dataset Summary",
        "| Dataset | Rows | Columns | Business Key | Exact Duplicates | Blank Cells | Invalid Anomalies | SHA-256 Verified |",
        "|---|---:|---:|---|---:|---:|---:|---|",
    ]
    for _, r in dataset_df.iterrows():
        md_lines.append(
            f"| `{r['dataset_name']}.csv` | {r['record_count']} | {r['column_count']} | `{r['business_key']}` | "
            f"{r['exact_duplicate_rows']} | {r['missing_blank_cells']} | {r['invalid_value_anomalies']} | {r['sha256_verified']} |"
        )
    md_lines.extend(
        [
            "",
            "## Missing & Invalid Field Findings",
            "| Dataset | Column | Blank | Placeholder (`N/A`) | Domain Invalid | Sample Keys |",
            "|---|---|---:|---:|---:|---|",
        ]
    )
    for _, r in flagged_missing.iterrows():
        md_lines.append(
            f"| `{r['dataset_name']}` | `{r['column_name']}` | {r['blank_missing_count']} | "
            f"{r['placeholder_na_count']} | {r['domain_invalid_count']} | `{r['sample_affected_keys']}` |"
        )
    md_lines.extend(
        [
            "",
            "## Duplicate & Customer Identity Findings",
            "| Dataset | Type | Key | Rows | Recommended Action |",
            "|---|---|---|---:|---|",
        ]
    )
    for _, r in dups_df.iterrows():
        md_lines.append(
            f"| `{r['dataset_name']}` | `{r['duplicate_type']}` | `{r['key_value']}` | {r['affected_csv_rows']} | {r['recommended_action']} |"
        )
    md_lines.extend(
        [
            "",
            "## Website vs Mobile Comparison",
            "| Dimension | Website (`website_orders.csv`) | Mobile (`mobile_orders.csv`) | Integration Guidance |",
            "|---|---|---|---|",
        ]
    )
    for _, r in comp_df.iterrows():
        md_lines.append(
            f"| `{r['dimension']}` | {r['website_orders_value']} | {r['mobile_orders_value']} | {r['integration_note']} |"
        )
    (docs_dir / "source_data_profile.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    print(summary_text)
    return {
        "dataset_profile": dataset_df,
        "data_type_report": types_df,
        "missing_values_report": missing_df,
        "duplicate_records_report": dups_df,
        "source_comparison_report": comp_df,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run full Member 1 profiling suite.")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    args = parser.parse_args()
    generate_all_reports(args.root.resolve())
