"""Write Member 5 reconciliation CSV reports and Markdown summary."""

from __future__ import annotations

import csv
from pathlib import Path

from src.reconciliation.reconciliation_rules import SCENARIO_META, SCENARIO_ORDER

RECONCILIATION_DETAIL_FIELDS = [
    "issue_id",
    "order_id",
    "source_system",
    "issue_type",
    "severity",
    "order_status",
    "payment_status",
    "delivery_status",
    "expected_amount",
    "actual_payment_amount",
    "difference_amount",
    "detection_timestamp",
    "recommended_action",
    "payment_id",
    "delivery_id",
    "order_reference_raw",
    "customer_id",
    "order_date",
]

RECONCILIATION_SUMMARY_FIELDS = [
    "metric_or_issue_type",
    "category",
    "severity",
    "issue_instance_count",
    "distinct_affected_orders",
    "total_actual_payment_inr",
    "total_abs_difference_inr",
    "output_csv",
    "notes",
]


def _write_csv(path: Path, fieldnames: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def write_reconciliation_reports(
    root: Path,
    issues: list[dict[str, str]],
    summary: dict,
    diagnostics: dict,
) -> dict[str, Path]:
    """Export reconciliation_summary.csv, reconciliation_details.csv, and all 6 scenario CSVs."""
    out_dir = root / "reports" / "reconciliation"
    out_dir.mkdir(parents=True, exist_ok=True)
    written: dict[str, Path] = {}

    details_path = out_dir / "reconciliation_details.csv"
    _write_csv(details_path, RECONCILIATION_DETAIL_FIELDS, issues)
    written["reconciliation_details"] = details_path

    # Per-scenario CSV files
    for itype in SCENARIO_ORDER:
        fname = SCENARIO_META[itype]["output_file"]
        subset = [r for r in issues if r["issue_type"] == itype]
        fpath = out_dir / fname
        _write_csv(fpath, RECONCILIATION_DETAIL_FIELDS, subset)
        written[itype] = fpath

    # Summary CSV: totals (explicitly separating overlapping instances vs distinct orders),
    # scenario breakdown, and payment coverage diagnostics (failed/pending/refunded vs missing)
    summary_rows = [
        {
            "metric_or_issue_type": "TOTAL_ISSUE_INSTANCES",
            "category": "overall_rollup",
            "severity": "INFO",
            "issue_instance_count": summary["total_issue_instances"],
            "distinct_affected_orders": summary["distinct_affected_orders"],
            "total_actual_payment_inr": "",
            "total_abs_difference_inr": "",
            "output_csv": "reconciliation_details.csv",
            "notes": "Sum of all 6 scenario flags (orders can appear in multiple scenarios; do not sum as unique orders)",
        },
        {
            "metric_or_issue_type": "DISTINCT_AFFECTED_ORDERS",
            "category": "overall_rollup",
            "severity": "INFO",
            "issue_instance_count": summary["total_issue_instances"],
            "distinct_affected_orders": summary["distinct_affected_orders"],
            "total_actual_payment_inr": "",
            "total_abs_difference_inr": "",
            "output_csv": "reconciliation_details.csv",
            "notes": f"Unique Orders.order_id impacted across all order-level scenarios (+ {summary['distinct_orphan_payments']} orphan payment)",
        },
    ]

    for row in summary["summary_rows"]:
        summary_rows.append(
            {
                "metric_or_issue_type": row["issue_type"],
                "category": "reconciliation_scenario",
                "severity": row["severity"],
                "issue_instance_count": row["issue_instance_count"],
                "distinct_affected_orders": row["distinct_affected_orders"],
                "total_actual_payment_inr": row["total_actual_payment_inr"],
                "total_abs_difference_inr": row["total_abs_difference_inr"],
                "output_csv": row["output_csv"],
                "notes": SCENARIO_META[row["issue_type"]]["recommended_action"],
            }
        )

    for cov_label, cnt in sorted(diagnostics.get("payment_coverage_breakdown", {}).items()):
        summary_rows.append(
            {
                "metric_or_issue_type": f"PAYMENT_COVERAGE::{cov_label}",
                "category": "payment_status_distinction",
                "severity": "INFO",
                "issue_instance_count": cnt,
                "distinct_affected_orders": cnt,
                "total_actual_payment_inr": "",
                "total_abs_difference_inr": "",
                "output_csv": "missing_payments.csv" if cov_label == "NO_PAYMENT_RECORD" else "",
                "notes": "Distinguishes orders with no payment row from failed, pending, refunded, and successful payments",
            }
        )

    summary_path = out_dir / "reconciliation_summary.csv"
    _write_csv(summary_path, RECONCILIATION_SUMMARY_FIELDS, summary_rows)
    written["reconciliation_summary"] = summary_path

    # Markdown report for fast client review
    md_lines = [
        "# ShopSphere Order Reconciliation Report (Member 5)",
        "",
        "## Executive Reconciliation Rollup",
        f"- **Total Issue Instances (Across 6 Scenarios):** `{summary['total_issue_instances']}`",
        f"- **Distinct Affected Orders:** `{summary['distinct_affected_orders']}` *(note: cancelled orders appear in both Scenario 4 and Scenario 6; issues are not blindly summed as unique orders)*",
        f"- **Orphan Payment Records (No Order Match):** `{summary['distinct_orphan_payments']}`",
        "",
        "## Scenario Breakdown",
        "| Issue Type | Severity | Issue Instances | Distinct Orders | Output CSV |",
        "|---|---|---:|---:|---|",
    ]
    for row in summary["summary_rows"]:
        md_lines.append(
            f"| `{row['issue_type']}` | {row['severity']} | {row['issue_instance_count']} | "
            f"{row['distinct_affected_orders']} | `{row['output_csv']}` |"
        )
    md_lines.extend(
        [
            "",
            "## Payment Status Distinction (Scenario 1 Safeguard)",
            "| Order Payment Coverage | Order Count | Classified as Missing Payment? |",
            "|---|---:|---|",
        ]
    )
    for cov_label, cnt in sorted(diagnostics.get("payment_coverage_breakdown", {}).items()):
        is_missing = "YES (`ORDER_WITHOUT_PAYMENT`)" if cov_label == "NO_PAYMENT_RECORD" else "NO (Payment row exists)"
        md_lines.append(f"| `{cov_label}` | {cnt} | {is_missing} |")

    md_path = out_dir / "reconciliation_report.md"
    md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    written["reconciliation_report_md"] = md_path
    return written
