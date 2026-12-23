"""Deterministic business rules for all six ShopSphere reconciliation scenarios."""

from __future__ import annotations

from collections import Counter, defaultdict
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Iterable

CENT = Decimal("0.01")
AMOUNT_TOLERANCE_INR = Decimal("0.01")

SCENARIO_ORDER = [
    "ORDER_WITHOUT_PAYMENT",
    "PAYMENT_WITHOUT_ORDER",
    "PAYMENT_AMOUNT_MISMATCH",
    "CANCELLED_WITH_SUCCESSFUL_PAYMENT",
    "PAID_WITHOUT_DELIVERY",
    "CANCELLED_ORDER_MARKED_DELIVERED",
]

SCENARIO_META = {
    "ORDER_WITHOUT_PAYMENT": {
        "severity": "HIGH",
        "output_file": "missing_payments.csv",
        "recommended_action": "Verify payment gateway logs or initiate follow-up payment collection",
    },
    "PAYMENT_WITHOUT_ORDER": {
        "severity": "CRITICAL",
        "output_file": "orphan_payments.csv",
        "recommended_action": "Investigate orphan payment reference and link valid order or initiate refund",
    },
    "PAYMENT_AMOUNT_MISMATCH": {
        "severity": "HIGH",
        "output_file": "payment_mismatches.csv",
        "recommended_action": "Audit partial payment, promo discrepancy, or gateway settlement shortfall",
    },
    "CANCELLED_WITH_SUCCESSFUL_PAYMENT": {
        "severity": "CRITICAL",
        "output_file": "cancelled_successful_payments.csv",
        "recommended_action": "Trigger customer refund workflow and verify cancellation settlement status",
    },
    "PAID_WITHOUT_DELIVERY": {
        "severity": "HIGH",
        "output_file": "paid_without_delivery.csv",
        "recommended_action": "Escalate fulfillment team to create shipment/tracking or verify delivery sync",
    },
    "CANCELLED_ORDER_MARKED_DELIVERED": {
        "severity": "CRITICAL",
        "output_file": "cancelled_delivered.csv",
        "recommended_action": "Audit courier proof of delivery vs cancellation timestamp; initiate reverse pickup or status correction",
    },
}


def _to_decimal(val) -> Decimal | None:
    """Parse numeric value into quantized 2-decimal INR Decimal, or None when missing/invalid."""
    if val is None:
        return None
    text = str(val).strip()
    if not text:
        return None
    try:
        d = Decimal(text)
        if not d.is_finite():
            return None
        return d.quantize(CENT, rounding=ROUND_HALF_UP)
    except (InvalidOperation, ValueError):
        return None


def _fmt_money(val: Decimal | None) -> str:
    return f"{val:.2f}" if val is not None else ""


def _infer_source_from_ref(raw_ref: str) -> str:
    upper = str(raw_ref or "").strip().upper()
    if upper.startswith("WEB"):
        return "website"
    if upper.startswith("MOB"):
        return "mobile"
    return "unknown"


def _compute_expected_amounts(order_items: Iterable[dict]) -> dict[str, Decimal | None]:
    """Compute Expected Order Amount = SUM(quantity * unit_price) per order.

    Returns None when an order has missing items or any item has NULL/invalid quantity or unit_price.
    """
    items_by_order: dict[str, list[dict]] = defaultdict(list)
    for item in order_items:
        oid = str(item.get("order_id") or "").strip()
        if oid:
            items_by_order[oid].append(item)

    expected: dict[str, Decimal | None] = {}
    for oid, items in items_by_order.items():
        total = Decimal("0.00")
        valid = True
        for it in items:
            qty_raw = it.get("quantity")
            price_dec = _to_decimal(it.get("unit_price"))
            if qty_raw in (None, "") or price_dec is None or price_dec < 0:
                valid = False
                break
            try:
                qty = int(qty_raw)
            except (TypeError, ValueError):
                valid = False
                break
            if qty <= 0:
                valid = False
                break
            total += (Decimal(qty) * price_dec).quantize(CENT, rounding=ROUND_HALF_UP)
        expected[oid] = total.quantize(CENT, rounding=ROUND_HALF_UP) if valid else None
    return expected


def classify_order_payment_coverage(order_payments: list[dict]) -> str:
    """Distinguish no payment record vs failed vs pending vs refunded vs successful."""
    if not order_payments:
        return "NO_PAYMENT_RECORD"
    statuses = {str(p.get("payment_status") or "").strip().lower() for p in order_payments}
    if "successful" in statuses:
        return "successful" if len(statuses) == 1 else "|".join(sorted(statuses))
    if statuses == {"failed"}:
        return "failed"
    if statuses == {"pending"}:
        return "pending"
    if statuses == {"refunded"}:
        return "refunded"
    return "|".join(sorted(statuses))


def evaluate_all_reconciliation_rules(
    *,
    orders: list[dict],
    order_items: list[dict],
    payments: list[dict],
    deliveries: list[dict],
    detection_timestamp: str,
    tolerance: Decimal = AMOUNT_TOLERANCE_INR,
) -> tuple[list[dict[str, str]], dict]:
    """Evaluate all six mandatory reconciliation rules deterministically.

    Returns (issue_rows, diagnostics) where issue_rows contain all required columns
    and diagnostics includes distinct affected orders and non-successful payment coverage counts.
    """
    expected_by_order = _compute_expected_amounts(order_items)
    order_by_id = {str(o["order_id"]).strip(): o for o in orders if str(o.get("order_id") or "").strip()}

    payments_by_order: dict[str, list[dict]] = defaultdict(list)
    orphan_payments: list[dict] = []
    for p in payments:
        oid = str(p.get("order_id") or "").strip()
        if oid and oid in order_by_id:
            payments_by_order[oid].append(p)
        else:
            orphan_payments.append(p)

    deliveries_by_order: dict[str, list[dict]] = defaultdict(list)
    for d in deliveries:
        oid = str(d.get("order_id") or "").strip()
        if oid and oid in order_by_id:
            deliveries_by_order[oid].append(d)

    raw_issues: list[dict[str, str]] = []
    payment_coverage_counts: Counter = Counter()

    def build_issue(
        *,
        issue_type: str,
        order_id: str,
        source_system: str,
        order_status: str,
        payment_status: str,
        delivery_status: str,
        expected_amount: Decimal | None,
        actual_payment_amount: Decimal | None,
        difference_amount: Decimal | None,
        payment_id: str = "",
        delivery_id: str = "",
        order_reference_raw: str = "",
        customer_id: str = "",
        order_date: str = "",
    ) -> dict[str, str]:
        meta = SCENARIO_META[issue_type]
        return {
            "issue_id": "",  # populated deterministically after sorting
            "order_id": order_id,
            "source_system": source_system,
            "issue_type": issue_type,
            "severity": meta["severity"],
            "order_status": order_status,
            "payment_status": payment_status,
            "delivery_status": delivery_status,
            "expected_amount": _fmt_money(expected_amount),
            "actual_payment_amount": _fmt_money(actual_payment_amount),
            "difference_amount": _fmt_money(difference_amount),
            "detection_timestamp": detection_timestamp,
            "recommended_action": meta["recommended_action"],
            "payment_id": payment_id,
            "delivery_id": delivery_id,
            "order_reference_raw": order_reference_raw,
            "customer_id": customer_id,
            "order_date": order_date,
        }

    # Evaluate order-centric Scenarios 1, 3, 4, 5, 6
    for oid in sorted(order_by_id.keys()):
        order = order_by_id[oid]
        source_system = str(order.get("source_system") or "").strip().lower()
        order_status = str(order.get("order_status") or "").strip().lower()
        customer_id = str(order.get("customer_id") or "").strip()
        order_date = str(order.get("order_date") or "").strip()

        expected_amt = expected_by_order.get(oid)
        if expected_amt is None:
            expected_amt = _to_decimal(order.get("total_amount"))

        ops = sorted(payments_by_order.get(oid, []), key=lambda x: str(x.get("payment_id") or ""))
        ods = sorted(deliveries_by_order.get(oid, []), key=lambda x: str(x.get("delivery_id") or ""))

        pay_status_label = classify_order_payment_coverage(ops)
        payment_coverage_counts[pay_status_label] += 1

        delv_status_label = (
            "|".join(sorted({str(d.get("delivery_status") or "").strip().lower() for d in ods}))
            if ods
            else "NO_DELIVERY_RECORD"
        )

        successful_ops = [p for p in ops if str(p.get("payment_status") or "").strip().lower() == "successful"]
        successful_amounts = [_to_decimal(p.get("payment_amount")) for p in successful_ops]
        valid_successful_amounts = [a for a in successful_amounts if a is not None]
        has_valid_successful_payment = bool(successful_ops) and len(valid_successful_amounts) == len(successful_ops)
        total_successful_paid = (
            sum(valid_successful_amounts, Decimal("0.00")).quantize(CENT, rounding=ROUND_HALF_UP)
            if successful_ops
            else Decimal("0.00")
        )

        payment_ids = "|".join(str(p.get("payment_id") or "") for p in ops)
        delivery_ids = "|".join(str(d.get("delivery_id") or "") for d in ods)
        src_ref = str(order.get("source_order_id") or "").strip()

        # SCENARIO 1: ORDER_WITHOUT_PAYMENT (only orders with zero payment rows)
        if not ops:
            raw_issues.append(
                build_issue(
                    issue_type="ORDER_WITHOUT_PAYMENT",
                    order_id=oid,
                    source_system=source_system,
                    order_status=order_status,
                    payment_status="NO_PAYMENT_RECORD",
                    delivery_status=delv_status_label,
                    expected_amount=expected_amt,
                    actual_payment_amount=Decimal("0.00"),
                    difference_amount=expected_amt,
                    delivery_id=delivery_ids,
                    order_reference_raw=src_ref,
                    customer_id=customer_id,
                    order_date=order_date,
                )
            )

        # SCENARIO 3: PAYMENT_AMOUNT_MISMATCH
        # Never evaluate when expected amount is unknown/invalid, or when order has no successful payments.
        if expected_amt is not None and has_valid_successful_payment:
            diff = (expected_amt - total_successful_paid).quantize(CENT, rounding=ROUND_HALF_UP)
            if abs(diff) > tolerance:
                raw_issues.append(
                    build_issue(
                        issue_type="PAYMENT_AMOUNT_MISMATCH",
                        order_id=oid,
                        source_system=source_system,
                        order_status=order_status,
                        payment_status=pay_status_label,
                        delivery_status=delv_status_label,
                        expected_amount=expected_amt,
                        actual_payment_amount=total_successful_paid,
                        difference_amount=diff,
                        payment_id="|".join(str(p.get("payment_id") or "") for p in successful_ops),
                        delivery_id=delivery_ids,
                        order_reference_raw=src_ref,
                        customer_id=customer_id,
                        order_date=order_date,
                    )
                )

        # SCENARIO 4: CANCELLED_WITH_SUCCESSFUL_PAYMENT
        if order_status == "cancelled" and successful_ops:
            diff = (
                (expected_amt - total_successful_paid).quantize(CENT, rounding=ROUND_HALF_UP)
                if expected_amt is not None
                else None
            )
            raw_issues.append(
                build_issue(
                    issue_type="CANCELLED_WITH_SUCCESSFUL_PAYMENT",
                    order_id=oid,
                    source_system=source_system,
                    order_status=order_status,
                    payment_status=pay_status_label,
                    delivery_status=delv_status_label,
                    expected_amount=expected_amt,
                    actual_payment_amount=total_successful_paid,
                    difference_amount=diff,
                    payment_id="|".join(str(p.get("payment_id") or "") for p in successful_ops),
                    delivery_id=delivery_ids,
                    order_reference_raw=src_ref,
                    customer_id=customer_id,
                    order_date=order_date,
                )
            )

        # SCENARIO 5: PAID_WITHOUT_DELIVERY
        if successful_ops and not ods:
            diff = (
                (expected_amt - total_successful_paid).quantize(CENT, rounding=ROUND_HALF_UP)
                if expected_amt is not None
                else None
            )
            raw_issues.append(
                build_issue(
                    issue_type="PAID_WITHOUT_DELIVERY",
                    order_id=oid,
                    source_system=source_system,
                    order_status=order_status,
                    payment_status=pay_status_label,
                    delivery_status="NO_DELIVERY_RECORD",
                    expected_amount=expected_amt,
                    actual_payment_amount=total_successful_paid,
                    difference_amount=diff,
                    payment_id="|".join(str(p.get("payment_id") or "") for p in successful_ops),
                    order_reference_raw=src_ref,
                    customer_id=customer_id,
                    order_date=order_date,
                )
            )

        # SCENARIO 6: CANCELLED_ORDER_MARKED_DELIVERED
        delivered_ods = [d for d in ods if str(d.get("delivery_status") or "").strip().lower() == "delivered"]
        if order_status == "cancelled" and delivered_ods:
            diff = (
                (expected_amt - total_successful_paid).quantize(CENT, rounding=ROUND_HALF_UP)
                if expected_amt is not None
                else None
            )
            raw_issues.append(
                build_issue(
                    issue_type="CANCELLED_ORDER_MARKED_DELIVERED",
                    order_id=oid,
                    source_system=source_system,
                    order_status=order_status,
                    payment_status=pay_status_label,
                    delivery_status="delivered",
                    expected_amount=expected_amt,
                    actual_payment_amount=total_successful_paid if ops else Decimal("0.00"),
                    difference_amount=diff,
                    payment_id=payment_ids,
                    delivery_id="|".join(str(d.get("delivery_id") or "") for d in delivered_ods),
                    order_reference_raw=src_ref,
                    customer_id=customer_id,
                    order_date=order_date,
                )
            )

    # Evaluate Scenario 2: PAYMENT_WITHOUT_ORDER
    for p in sorted(orphan_payments, key=lambda x: str(x.get("payment_id") or "")):
        pid = str(p.get("payment_id") or "").strip()
        raw_ref = str(p.get("order_reference_raw") or "").strip()
        pamt = _to_decimal(p.get("payment_amount"))
        pstatus = str(p.get("payment_status") or "").strip().lower()
        pdate = str(p.get("payment_date") or "").strip()
        diff = (-pamt).quantize(CENT, rounding=ROUND_HALF_UP) if pamt is not None else None
        raw_issues.append(
            build_issue(
                issue_type="PAYMENT_WITHOUT_ORDER",
                order_id="",
                source_system=_infer_source_from_ref(raw_ref),
                order_status="NO_ORDER_RECORD",
                payment_status=pstatus,
                delivery_status="UNKNOWN",
                expected_amount=None,
                actual_payment_amount=pamt,
                difference_amount=diff,
                payment_id=pid,
                order_reference_raw=raw_ref,
                order_date=pdate,
            )
        )

    scenario_rank = {name: idx for idx, name in enumerate(SCENARIO_ORDER)}
    raw_issues.sort(
        key=lambda r: (
            scenario_rank.get(r["issue_type"], 99),
            r["order_id"],
            r["payment_id"],
            r["delivery_id"],
        )
    )
    for idx, row in enumerate(raw_issues, start=1):
        row["issue_id"] = f"REC-{idx:03d}"

    diagnostics = {
        "total_orders_evaluated": len(order_by_id),
        "payment_coverage_breakdown": dict(sorted(payment_coverage_counts.items())),
        "orphan_payments_count": len(orphan_payments),
    }
    return raw_issues, diagnostics


def summarize_reconciliation_issues(issues: list[dict[str, str]]) -> dict:
    """Summarize total issue instances, distinct affected orders, and per-type counts."""
    counts_by_type: Counter = Counter(r["issue_type"] for r in issues)
    distinct_orders_by_type: dict[str, set[str]] = defaultdict(set)
    distinct_all_orders: set[str] = set()
    distinct_orphan_payments: set[str] = set()

    for r in issues:
        oid = r["order_id"].strip()
        itype = r["issue_type"]
        if oid:
            distinct_all_orders.add(oid)
            distinct_orders_by_type[itype].add(oid)
        elif r.get("payment_id"):
            distinct_orphan_payments.add(r["payment_id"].strip())

    summary_rows = []
    for itype in SCENARIO_ORDER:
        sub = [r for r in issues if r["issue_type"] == itype]
        total_diff = sum(
            (abs(Decimal(r["difference_amount"])) for r in sub if r["difference_amount"]),
            Decimal("0.00"),
        ).quantize(CENT, rounding=ROUND_HALF_UP)
        total_paid = sum(
            (Decimal(r["actual_payment_amount"]) for r in sub if r["actual_payment_amount"]),
            Decimal("0.00"),
        ).quantize(CENT, rounding=ROUND_HALF_UP)
        summary_rows.append(
            {
                "issue_type": itype,
                "severity": SCENARIO_META[itype]["severity"],
                "issue_instance_count": counts_by_type.get(itype, 0),
                "distinct_affected_orders": len(distinct_orders_by_type.get(itype, set())),
                "total_actual_payment_inr": f"{total_paid:.2f}",
                "total_abs_difference_inr": f"{total_diff:.2f}",
                "output_csv": SCENARIO_META[itype]["output_file"],
            }
        )

    return {
        "total_issue_instances": len(issues),
        "distinct_affected_orders": len(distinct_all_orders),
        "distinct_orphan_payments": len(distinct_orphan_payments),
        "counts_by_issue_type": {k: counts_by_type.get(k, 0) for k in SCENARIO_ORDER},
        "summary_rows": summary_rows,
    }
