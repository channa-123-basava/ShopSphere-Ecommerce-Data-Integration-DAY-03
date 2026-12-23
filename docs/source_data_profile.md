# ShopSphere Source Data Profiling Report (Member 1)

## Reproducible Execution
```bash
python src/profiling/generate_profile_report.py
```

## Dataset Summary
| Dataset | Rows | Columns | Business Key | Exact Duplicates | Blank Cells | Invalid Anomalies | SHA-256 Verified |
|---|---:|---:|---|---:|---:|---:|---|
| `website_orders.csv` | 41 | 7 | `website_order_id` | 1 | 0 | 1 | True |
| `mobile_orders.csv` | 31 | 7 | `mobile_order_id` | 1 | 0 | 1 | True |
| `customers.csv` | 26 | 6 | `customer_id` | 0 | 2 | 0 | True |
| `products.csv` | 12 | 6 | `product_id` | 0 | 0 | 1 | True |
| `payments.csv` | 70 | 6 | `payment_id` | 1 | 0 | 1 | True |
| `deliveries.csv` | 69 | 6 | `delivery_id` | 0 | 0 | 1 | True |

## Missing & Invalid Field Findings
| Dataset | Column | Blank | Placeholder (`N/A`) | Domain Invalid | Sample Keys |
|---|---|---:|---:|---:|---|
| `website_orders` | `unit_price` | 0 | 1 | 0 | `WEB1022=N/A` |
| `mobile_orders` | `selling_price` | 0 | 0 | 1 | `MOB2019=-50.00` |
| `customers` | `email` | 1 | 0 | 0 | `C012=<BLANK>` |
| `customers` | `city` | 1 | 0 | 0 | `C020=<BLANK>` |
| `products` | `stock_quantity` | 0 | 1 | 0 | `PROD112=N/A` |
| `payments` | `payment_amount` | 0 | 0 | 1 | `PAY0053=-120.00` |
| `deliveries` | `delivery_date` | 0 | 0 | 1 | `DEL0056(28/02/2026<2026-03-01)` |

## Duplicate & Customer Identity Findings
| Dataset | Type | Key | Rows | Recommended Action |
|---|---|---|---:|---|
| `website_orders` | `EXACT_ROW_DUPLICATE` | `WEB1005` | 6|42 | Deduplicate exact duplicate row in downstream cleaning |
| `mobile_orders` | `EXACT_ROW_DUPLICATE` | `MOB2005` | 6|32 | Deduplicate exact duplicate row in downstream cleaning |
| `payments` | `EXACT_ROW_DUPLICATE` | `PAY0005` | 6|71 | Deduplicate exact duplicate row in downstream cleaning |
| `customers` | `SHARED_NORMALIZED_MOBILE_ALIAS` | `9876510003 (C003,C026)` | 4|27 | Resolve via approved customer_identity_crosswalk.csv (C026 -> C003) |
| `customers` | `SHARED_CUSTOMER_NAME` | `ishaan patel (C003,C026)` | 4|27 | Never merge by name alone; use crosswalk + verified mobile |

## Website vs Mobile Comparison
| Dimension | Website (`website_orders.csv`) | Mobile (`mobile_orders.csv`) | Integration Guidance |
|---|---|---|---|
| `record_count_raw` | 41 | 31 | Website has 41 raw rows (40 unique); Mobile has 31 raw rows (30 unique) |
| `order_identifier_column` | website_order_id (WEB1001..WEB1040) | mobile_order_id (MOB2001..MOB2030) | Map to canonical order_id = WEB-<id> / MOB-<id> + source_system |
| `customer_key_column` | customer_id (direct ID + C026 alias) | customer_mobile (plain, hyphenated, +91 prefixed) | Website uses customer_identity_crosswalk.csv; Mobile requires last-10-digit unique match |
| `product_key_column` | product_id (PROD101..PROD112) | item_code (ITEM501..ITEM512) | Mobile item_code maps via product_id_crosswalk.csv to PRODxxx |
| `date_column_and_formats` | order_date (DD/MM/YYYY, DD-Mon-YYYY, DD-MM-YYYY, YYYY-MM-DD) | purchase_date (DD/MM/YYYY, DD-Mon-YYYY, DD-MM-YYYY, YYYY-MM-DD) | Day-first parsing required for slash/dash numeric dates -> ISO YYYY-MM-DD |
| `quantity_column` | quantity (int 1..3) | item_quantity (int 1..4) | Rename both to canonical quantity |
| `price_column_and_anomalies` | unit_price (contains N/A on WEB1022) | selling_price (contains -50.00 on MOB2019) | Rename to unit_price; reject N/A and negative prices -> NULL + quarantine |
| `status_column_and_variants` | order_status (CANCELLED|Cancelled|Confirmed|DELIVERED|Delivered|PROCESSING|Returned|Shipped|cancelled|placed) | status (Cancelled|Delivered|IN TRANSIT|Pending|Processing|confirmed|returned) | Normalize case + map 'IN TRANSIT'->shipped, 'Canceled'->cancelled |
| `unmatched_customer_references` | C999 | 9999999999 | Flag unmatched customers (C999, 9999999999); never guess or fuzzy merge |
| `unmatched_product_references` | PROD999 | ITEM999 | Flag unmatched products (PROD999, ITEM999); never invent products |
| `cross_dataset_payment_coverage` | missing_payment=WEB1010 | missing_payment=MOB2006 | Orphan payment order_references=WEB9999 |
| `cross_dataset_delivery_coverage` | missing_delivery=WEB1016 | missing_delivery=MOB2006 | Orphan delivery order_references=MOB2999 |
