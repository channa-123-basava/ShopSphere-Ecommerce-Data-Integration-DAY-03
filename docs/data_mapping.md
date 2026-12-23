# Data mapping and canonical integration contract

## 1. Inputs & Modules
The six raw CSVs in `data/raw/` and four reference files in `data/reference/` are preserved immutably.
Member 2 integration runs via `src/integration/`:
- `map_customers.py` -> `data/processed/customer_mapping_output.csv`
- `map_products.py` -> `data/processed/product_mapping_output.csv`
- `map_website_orders.py` -> canonical website order rows
- `map_mobile_orders.py` -> canonical mobile order rows
- `integrate_orders.py` -> `data/processed/unified_orders.csv` & `data/processed/integration_exceptions.csv`
- `validate_mappings.py` -> contract validation assertions
- Existing handover scripts preserved: `run_member2.py`, `test_member2.py`, and `docs/member2_integration.md`.

## 2. Canonical Order Identifiers
- Website: `order_id = 'WEB-' + website_order_id`; `source_system = 'website'`; `source_order_id = website_order_id`.
- Mobile: `order_id = 'MOB-' + mobile_order_id`; `source_system = 'mobile'`; `source_order_id = mobile_order_id`.
- Deterministic guarantee: the same `(source_system, source_order_id)` always produces the identical `order_id`.
- `Payments.order_reference` and `Deliveries.order_reference` (`WEB...` or `MOB...`) map via the same prefix rule while retaining `order_reference_raw` for audit. Unknown references (`WEB9999`, `MOB2999`) are flagged as orphans, never silently discarded.

## 3. Website vs Mobile Field Mapping
| Canonical Column | Website Source (`website_orders.csv`) | Mobile Source (`mobile_orders.csv`) | Rule |
|---|---|---|---|
| `order_id` | `'WEB-' + website_order_id` | `'MOB-' + mobile_order_id` | Deterministic prefixed key |
| `source_system` | `'website'` | `'mobile'` | Fixed lowercase enum per `config/project_contract.yaml` & `sql/schema_contract.sql` |
| `source_order_id` | `website_order_id` | `mobile_order_id` | Preserved raw source key |
| `customer_id` | `customer_id` -> crosswalk | `customer_mobile` -> unique 10-digit lookup | Crosswalk first (`C026->C003`), unique mobile fallback; never match by name alone |
| `product_id` | `product_id` -> crosswalk + master | `item_code` -> `product_id_crosswalk.csv` | `ITEM501..ITEM512` -> `PROD101..PROD112`; `PROD999`/`ITEM999` flagged |
| `order_date` | `order_date` | `purchase_date` | Day-first parsing (`%Y-%m-%d`, `%d/%m/%Y`, `%d-%m-%Y`, `%d-%b-%Y`) -> ISO `YYYY-MM-DD` |
| `quantity` | `quantity` | `item_quantity` | Positive integer |
| `unit_price` | `unit_price` | `selling_price` | Non-negative `DECIMAL(12,2)` (`N/A` & `-50.00` rejected -> blank + exception) |
| `order_amount` | `quantity * unit_price` | `item_quantity * selling_price` | Calculated `DECIMAL(12,2)` INR; blank when unit_price/quantity missing |
| `order_status` | `order_status` | `status` | Lowercased + alias normalized (`Canceled->cancelled`, `In Transit->shipped`) |

## 4. Customer Mapping Guardrails
- Website `customer_id` resolves exclusively through `data/reference/customer_identity_crosswalk.csv` (`C026` collapses to `C003`, leaving 25 canonical customers).
- Mobile `customer_mobile` is stripped of non-digits and truncated to the last 10 digits. It maps to a canonical customer **only** when exactly one canonical customer shares that 10-digit number.
- **Name-only matching is strictly prohibited** (`ISHAAN PATEL` is resolved only via crosswalk + verified mobile, never name similarity).
- Unmatched references (`C999`, `9999999999`) remain blank (`SQL NULL` downstream) and are recorded in `data/processed/integration_exceptions.csv`.

## 5. Product Mapping Rules
- Website `product_id` and mobile `item_code` both resolve through `data/reference/product_id_crosswalk.csv` and are verified against `data/raw/products.csv`.
- Deliberate unknown references (`PROD999` on `WEB1012`, `ITEM999` on `MOB2012`) are left blank and flagged in `integration_exceptions.csv`.

## 6. Unified Output Contract (70 Accepted Source Orders)
Schema (`data/processed/unified_orders.csv`):
`order_id, source_system, source_order_id, customer_id, product_id, order_date, quantity, unit_price, order_amount, order_status`
- 40 website orders + 30 mobile orders = 70 unique orders (`WEB1005` and `MOB2005` exact duplicates removed and logged).
- Downstream `Order_Items` uses `order_item_id = order_id + '-01'` (one item per order in the starter dataset).

## 7. Canonical Statuses & Quality Rules
- **Order**: `placed, confirmed, processing, shipped, delivered, cancelled, returned, pending` (`Canceled -> cancelled`, `In Transit -> shipped` in order source).
- **Payment**: `successful, failed, pending, refunded` (`SUCCESS / successful  -> successful`).
- **Delivery**: `pending, dispatched, in_transit, delivered, returned, failed` (`In Transit -> in_transit`).
- **Amounts**: `order_amount = quantity * unit_price`, INR 2 decimals; payment mismatch tolerance ₹0.01 against `SUM(successful payment_amount)`.
- **Incremental loads**: Source datasets lack `updated_at`; downstream Member 4 loaders use idempotent upserts on business keys plus SHA-256 `record_hash` change detection and batch audit metadata.
