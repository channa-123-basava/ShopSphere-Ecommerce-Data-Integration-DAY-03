"""Member 1: Source Data Discovery and Profiling package."""

from pathlib import Path

DEFAULT_ROOT = Path(__file__).resolve().parents[2]
RAW_DATASETS = (
    "website_orders",
    "mobile_orders",
    "customers",
    "products",
    "payments",
    "deliveries",
)
REFERENCE_DATASETS = (
    "product_id_crosswalk",
    "customer_identity_crosswalk",
    "city_standardization",
    "known_test_scenarios",
)
BUSINESS_KEYS = {
    "website_orders": "website_order_id",
    "mobile_orders": "mobile_order_id",
    "customers": "customer_id",
    "products": "product_id",
    "payments": "payment_id",
    "deliveries": "delivery_id",
}
