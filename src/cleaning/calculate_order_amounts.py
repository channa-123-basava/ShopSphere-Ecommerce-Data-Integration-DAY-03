"""Member 3: Calculate order line amounts and order totals, and evaluate payment discrepancies."""

from __future__ import annotations

from collections import defaultdict
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from src.cleaning import CENT, MAX_AMOUNT


def calculate_line_amount(quantity: str, unit_price: str) -> str:
    """Compute Line Amount = Quantity x Unit Price; return blank if either input is missing/invalid."""
    q_txt = str(quantity or "").strip()
    u_txt = str(unit_price or "").strip()
    if not q_txt or not u_txt:
        return ""
    try:
        qty = Decimal(q_txt)
        price = Decimal(u_txt)
        if not qty.is_finite() or not price.is_finite() or qty <= 0 or price < 0:
            return ""
        total = (qty * price).quantize(CENT, rounding=ROUND_HALF_UP)
        if total > MAX_AMOUNT:
            return ""
        return f"{total:.2f}"
    except (InvalidOperation, ValueError):
        return ""


def compute_order_totals(order_items: list[dict[str, str]]) -> dict[str, str]:
    """Aggregate order total_amount from order items; blank if any item line_amount is unknown."""
    by_order: dict[str, list[str]] = defaultdict(list)
    for item in order_items:
        by_order[item["order_id"]].append(item["line_amount"])

    totals: dict[str, str] = {}
    for oid, amounts in by_order.items():
        if not amounts or any(a == "" for a in amounts):
            totals[oid] = ""
        else:
            total = sum((Decimal(a) for a in amounts), Decimal("0.00")).quantize(CENT, rounding=ROUND_HALF_UP)
            totals[oid] = f"{total:.2f}"
    return totals


def evaluate_payment_discrepancy(
    order_total: str,
    successful_payments: list[str],
    tolerance: Decimal = CENT,
) -> tuple[str, str, bool]:
    """Compare order total vs sum of successful payments without mutating amounts.

    Returns (successful_payment_sum, difference_str, is_mismatch).
    """
    if not successful_payments or any(p == "" for p in successful_payments):
        return "", "", False
    pay_sum = sum((Decimal(p) for p in successful_payments), Decimal("0.00")).quantize(CENT)
    if not str(order_total or "").strip():
        return f"{pay_sum:.2f}", "", False
    diff = (Decimal(order_total) - pay_sum).quantize(CENT)
    return f"{pay_sum:.2f}", f"{diff:.2f}", abs(diff) > tolerance
