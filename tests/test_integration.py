"""Unit and acceptance tests for Member 2 modular integration scripts."""

from __future__ import annotations

from pathlib import Path

from src.integration import (
    normalize_mobile,
    normalize_order_status,
    parse_iso_date,
    resolve_order_reference,
)
from src.integration.integrate_orders import integrate_all_orders
from src.integration.map_customers import build_customer_matcher
from src.integration.map_products import build_product_matcher
from src.integration.validate_mappings import validate_all_mappings

ROOT = Path(__file__).resolve().parents[1]


def test_helpers():
    assert normalize_mobile("+91 98765 10003") == "9876510003"
    assert normalize_mobile("98765-10009") == "9876510009"
    assert normalize_mobile("12345") == ""
    assert parse_iso_date("07/01/2026") == "2026-01-07"
    assert parse_iso_date("08-Jan-2026") == "2026-01-08"
    assert parse_iso_date("11-01-2026") == "2026-01-11"
    assert normalize_order_status("IN TRANSIT") == "shipped"
    assert normalize_order_status("Canceled") == "cancelled"
    assert resolve_order_reference("WEB1001") == "WEB-WEB1001"
    assert resolve_order_reference("MOB2004") == "MOB-MOB2004"


def test_customer_and_product_matchers():
    cm = build_customer_matcher(ROOT)
    assert cm.resolve_website_customer("C026")[0] == "C003"
    assert cm.resolve_website_customer("C999")[0] == ""
    assert cm.resolve_mobile_customer("+91 98765 10012")[0] == "C012"
    assert cm.resolve_mobile_customer("9999999999")[0] == ""

    pm = build_product_matcher(ROOT)
    assert pm.resolve_website_product("PROD103")[0] == "PROD103"
    assert pm.resolve_website_product("PROD999")[0] == ""
    assert pm.resolve_mobile_item("ITEM501")[0] == "PROD101"
    assert pm.resolve_mobile_item("ITEM999")[0] == ""


def test_full_integration_and_validation():
    integrate_all_orders(ROOT)
    summary = validate_all_mappings(ROOT)
    assert summary["status"] == "PASS"
    assert summary["unified_orders"] == 70
