# Data mapping and canonical integration contract

## Inputs
The six raw files and their exact columns are defined in the challenge brief and are reproduced unchanged in `data/raw/`. The reference crosswalk files are supplied so the team has one deterministic answer for product and customer identity matching.

## Canonical order identifiers
- Website: `order_id = 'WEB-' + website_order_id`; `source_system = 'website'`; `source_order_id = website_order_id`.
- Mobile: `order_id = 'MOB-' + mobile_order_id`; `source_system = 'mobile'`; `source_order_id = mobile_order_id`.
- `Payments.order_reference` and `Deliveries.order_reference` contain the original source order ID (`WEB...` or `MOB...`). Resolve them using that prefix and the same order-ID rule. Keep the raw reference for audit. Unknown references are orphans, not silently discarded.

## Product mapping
- Website `product_id` maps directly to `product_id` in the product master.
- Mobile `item_code` maps through `data/reference/product_id_crosswalk.csv` to canonical `product_id`.
- `ITEM999` and `PROD999` are deliberate unknown references. Flag/quarantine them; do not guess a product.

## Customer mapping
- Website `customer_id` maps through `customer_identity_crosswalk.csv` to `canonical_customer_id`.
- Mobile `customer_mobile` is normalised to the last 10 digits and matched to `customers.mobile_number` after the same normalisation. The customer crosswalk collapses the known C026 alias to C003.
- If no unique customer match exists, flag/quarantine or retain with NULL customer_id. Do not fuzzy-merge different people.

## Unified order output (one row per source order in this starter pack)
`order_id, source_system, source_order_id, customer_id, product_id, order_date, quantity, unit_price, order_amount, order_status`

Use `order_item_id = order_id + '-01'` when loading `Order_Items`. The provided dataset contains one item per order; do not add multiple line items that are not present in source data.

## Canonical statuses
- Order: `placed, confirmed, processing, shipped, delivered, cancelled, returned, pending`. Map spelling/case/whitespace variants using this fixed rule: `Canceled` → `cancelled`; `In Transit` in an order source → `shipped`; `In Transit` in the delivery source → `in_transit`.
- Payment: `successful, failed, pending, refunded`.
- Delivery: `pending, dispatched, in_transit, delivered, returned, failed`.

Do not invent a status from a different table. Keep `raw_status` in staging or audit output.

## Amount and quality rules
- `order_amount = quantity * unit_price`; there are no discount, tax or shipping fields in the brief, so do not calculate them.
- Monetary values are INR with two decimal places. Payment mismatch tolerance is ₹0.01. Compare order amount to the sum of successful payment amounts.
- A missing payment is different from a failed payment. A payment with an unknown order reference is an orphan.
- A missing delivery is different from a pending delivery row.
- Keep rejected rows and reasons in `data/quarantine/`; don't silently delete invalid records.
- Remove exact duplicate records by the agreed business key. If the same key has conflicting values, quarantine it for review.

## Incremental loads
The supplied source layouts do not include `updated_at`. For the hackathon, use idempotent upserts on source business keys (`source_system + source_order_id`, `payment_id`, `delivery_id`) and a stable row hash to detect changed rows. Record `batch_id` and `ingested_at`. Explain that a production feed should use source `updated_at` / change-data-capture when provided.
