-- ShopSphere Member 5: Power BI Star Schema Reporting Views
-- Database: ShopSphere_Ecommerce_DB (MySQL 8.0)
-- Preserves all six original core tables untouched while exposing clean Star Schema views
-- (Dimensions + Facts) with zero fan-out and single-direction 1:* keys for Power BI.

USE ShopSphere_Ecommerce_DB;

-- =============================================================================
-- DIMENSION 1: DimDate (Role-playing calendar covering all Order/Payment/Delivery dates)
-- =============================================================================
CREATE OR REPLACE VIEW vw_bi_dim_date AS
WITH RECURSIVE date_bounds AS (
  SELECT
    MIN(dt) AS min_dt,
    MAX(dt) AS max_dt
  FROM (
    SELECT order_date AS dt FROM Orders WHERE order_date IS NOT NULL
    UNION ALL
    SELECT payment_date AS dt FROM Payments WHERE payment_date IS NOT NULL
    UNION ALL
    SELECT dispatch_date AS dt FROM Deliveries WHERE dispatch_date IS NOT NULL
    UNION ALL
    SELECT delivery_date AS dt FROM Deliveries WHERE delivery_date IS NOT NULL
  ) all_dates
),
calendar AS (
  SELECT min_dt AS full_date, max_dt FROM date_bounds
  UNION ALL
  SELECT DATE_ADD(full_date, INTERVAL 1 DAY), max_dt
  FROM calendar
  WHERE full_date < max_dt
)
SELECT
  CAST(DATE_FORMAT(full_date, '%Y%m%d') AS SIGNED) AS date_key,
  full_date,
  DAY(full_date) AS day,
  MONTH(full_date) AS month,
  DATE_FORMAT(full_date, '%b') AS month_short,
  DATE_FORMAT(full_date, '%M') AS month_name,
  DATE_FORMAT(full_date, '%Y-%m') AS month_year,
  CONCAT(DATE_FORMAT(full_date, '%b'), ' ', YEAR(full_date)) AS month_year_label,
  QUARTER(full_date) AS quarter,
  CONCAT('Q', QUARTER(full_date), ' ', YEAR(full_date)) AS quarter_year,
  YEAR(full_date) AS year,
  DAYOFWEEK(full_date) AS day_of_week,
  DATE_FORMAT(full_date, '%W') AS day_name
FROM calendar;

-- =============================================================================
-- DIMENSION 2: DimCustomer (Includes explicit UNKNOWN surrogate for unmatched orders)
-- =============================================================================
CREATE OR REPLACE VIEW vw_bi_dim_customer AS
WITH cust_orders AS (
  SELECT
    customer_id,
    COUNT(DISTINCT order_id) AS order_count
  FROM Orders
  WHERE customer_id IS NOT NULL
  GROUP BY customer_id
)
SELECT
  c.customer_id AS customer_key,
  c.customer_id,
  c.customer_name,
  COALESCE(c.city, 'Unknown') AS city,
  c.registration_date,
  COALESCE(co.order_count, 0) AS lifetime_orders,
  CASE
    WHEN COALESCE(co.order_count, 0) > 1 THEN 'Repeat Customer'
    WHEN COALESCE(co.order_count, 0) = 1 THEN 'One-Time Customer'
    ELSE 'No Orders'
  END AS customer_segment,
  1 AS is_known_customer
FROM Customers c
LEFT JOIN cust_orders co ON c.customer_id = co.customer_id
UNION ALL
SELECT
  'UNKNOWN' AS customer_key,
  NULL AS customer_id,
  'Unmatched Customer' AS customer_name,
  'Unknown' AS city,
  NULL AS registration_date,
  0 AS lifetime_orders,
  'Unmatched Reference' AS customer_segment,
  0 AS is_known_customer;

-- =============================================================================
-- DIMENSION 3: DimProduct (Includes explicit UNKNOWN surrogate & configurable threshold <= 5)
-- =============================================================================
CREATE OR REPLACE VIEW vw_bi_dim_product AS
SELECT
  p.product_id AS product_key,
  p.product_id,
  p.product_name,
  COALESCE(p.category, 'Unmapped Product') AS category,
  COALESCE(p.brand, 'Unknown') AS brand,
  p.unit_price,
  p.stock_quantity,
  CASE
    WHEN p.stock_quantity IS NULL THEN 'Critical - Unknown Stock'
    WHEN p.stock_quantity <= 5 THEN 'High Risk - Low Stock (<=5)'
    WHEN p.stock_quantity <= 15 THEN 'Watch - Moderate Stock'
    ELSE 'Healthy Stock'
  END AS stock_risk,
  CASE
    WHEN p.stock_quantity IS NULL OR p.stock_quantity <= 5 THEN 1
    ELSE 0
  END AS is_low_stock,
  1 AS is_known_product
FROM Products p
UNION ALL
SELECT
  'UNKNOWN' AS product_key,
  NULL AS product_id,
  'Unmapped Product' AS product_name,
  'Unmapped Product' AS category,
  'Unknown' AS brand,
  NULL AS unit_price,
  NULL AS stock_quantity,
  'Unmapped Reference' AS stock_risk,
  0 AS is_low_stock,
  0 AS is_known_product;

-- =============================================================================
-- DIMENSION 4: DimSource
-- =============================================================================
CREATE OR REPLACE VIEW vw_bi_dim_source AS
SELECT 'website' AS source_system, 'Website' AS source_label, 'Web Storefront' AS channel_type, 1 AS sort_order
UNION ALL
SELECT 'mobile' AS source_system, 'Mobile App' AS source_label, 'Mobile Application' AS channel_type, 2 AS sort_order
UNION ALL
SELECT 'unknown' AS source_system, 'Unknown' AS source_label, 'Unmatched Reference' AS channel_type, 3 AS sort_order;

-- =============================================================================
-- DIMENSION 5: DimOrderStatus (Shared global status filter without fact-to-fact ambiguity)
-- =============================================================================
CREATE OR REPLACE VIEW vw_bi_dim_order_status AS
SELECT 'placed' AS order_status, 'Placed' AS status_label, 'Active Pipeline' AS status_group, 1 AS sort_order
UNION ALL SELECT 'pending', 'Pending', 'Active Pipeline', 2
UNION ALL SELECT 'confirmed', 'Confirmed', 'Active Pipeline', 3
UNION ALL SELECT 'processing', 'Processing', 'Active Pipeline', 4
UNION ALL SELECT 'shipped', 'Shipped', 'Fulfillment', 5
UNION ALL SELECT 'delivered', 'Delivered', 'Completed', 6
UNION ALL SELECT 'returned', 'Returned', 'Exception / Reverse', 7
UNION ALL SELECT 'cancelled', 'Cancelled', 'Cancelled', 8
UNION ALL SELECT 'NO_ORDER_RECORD', 'No Order Record', 'Orphan Exception', 9;

-- =============================================================================
-- FACT 1: FactOrders (1 row per Order = 70 rows)
-- =============================================================================
CREATE OR REPLACE VIEW vw_bi_fact_orders AS
SELECT
  f.order_id,
  f.source_order_id,
  f.customer_id,
  COALESCE(f.customer_id, 'UNKNOWN') AS customer_key,
  f.source_system,
  f.order_date,
  CAST(DATE_FORMAT(f.order_date, '%Y%m%d') AS SIGNED) AS order_date_key,
  f.order_status,
  f.order_total_amount_inr,
  f.gross_order_value_inr,
  f.active_order_value_inr,
  f.total_units,
  f.successful_paid_inr,
  f.refunded_inr,
  f.net_paid_revenue_inr,
  f.pending_payment_inr,
  f.failed_txn_count,
  f.payment_txn_count,
  f.payment_statuses,
  f.delivery_txn_count,
  f.delivery_statuses,
  CASE WHEN f.payment_txn_count > 0 THEN 1 ELSE 0 END AS has_payment_record,
  CASE WHEN f.delivery_txn_count > 0 THEN 1 ELSE 0 END AS has_delivery_record
FROM vw_bi_order_financials f;

-- =============================================================================
-- FACT 2: FactOrderItems (1 row per Order Item = 70 rows)
-- =============================================================================
CREATE OR REPLACE VIEW vw_bi_fact_order_items AS
SELECT
  oi.order_item_id,
  oi.order_id,
  o.order_date,
  CAST(DATE_FORMAT(o.order_date, '%Y%m%d') AS SIGNED) AS order_date_key,
  o.source_system,
  COALESCE(o.customer_id, 'UNKNOWN') AS customer_key,
  oi.product_id,
  COALESCE(oi.product_id, 'UNKNOWN') AS product_key,
  o.order_status,
  oi.quantity,
  oi.unit_price,
  oi.line_amount,
  CASE
    WHEN o.order_status NOT IN ('cancelled', 'returned') THEN oi.line_amount
    ELSE 0.00
  END AS active_line_amount
FROM Order_Items oi
JOIN Orders o ON oi.order_id = o.order_id;

-- =============================================================================
-- FACT 3: FactPayments (1 row per Payment Transaction = 69 rows)
-- =============================================================================
CREATE OR REPLACE VIEW vw_bi_fact_payments AS
SELECT
  p.payment_id,
  p.order_id,
  p.order_reference_raw,
  COALESCE(
    o.source_system,
    CASE
      WHEN UPPER(p.order_reference_raw) LIKE 'WEB%' THEN 'website'
      WHEN UPPER(p.order_reference_raw) LIKE 'MOB%' THEN 'mobile'
      ELSE 'unknown'
    END
  ) AS source_system,
  COALESCE(o.customer_id, 'UNKNOWN') AS customer_key,
  COALESCE(o.order_status, 'NO_ORDER_RECORD') AS order_status,
  o.order_date,
  CAST(DATE_FORMAT(o.order_date, '%Y%m%d') AS SIGNED) AS order_date_key,
  p.payment_date,
  CAST(DATE_FORMAT(p.payment_date, '%Y%m%d') AS SIGNED) AS payment_date_key,
  COALESCE(p.payment_method, 'Unknown') AS payment_method,
  p.payment_amount,
  p.payment_status,
  CASE WHEN p.order_id IS NULL THEN 1 ELSE 0 END AS is_orphan_payment
FROM Payments p
LEFT JOIN Orders o ON p.order_id = o.order_id;

-- =============================================================================
-- FACT 4: FactDeliveries (1 row per Delivery Transaction = 69 rows)
-- =============================================================================
CREATE OR REPLACE VIEW vw_bi_fact_deliveries AS
SELECT
  d.delivery_id,
  d.order_id,
  d.order_reference_raw,
  COALESCE(
    o.source_system,
    CASE
      WHEN UPPER(d.order_reference_raw) LIKE 'WEB%' THEN 'website'
      WHEN UPPER(d.order_reference_raw) LIKE 'MOB%' THEN 'mobile'
      ELSE 'unknown'
    END
  ) AS source_system,
  COALESCE(o.customer_id, 'UNKNOWN') AS customer_key,
  COALESCE(o.order_status, 'NO_ORDER_RECORD') AS order_status,
  o.order_date,
  CAST(DATE_FORMAT(o.order_date, '%Y%m%d') AS SIGNED) AS order_date_key,
  COALESCE(d.courier_partner, 'Unknown') AS courier_partner,
  d.dispatch_date,
  d.delivery_date,
  CAST(DATE_FORMAT(d.delivery_date, '%Y%m%d') AS SIGNED) AS delivery_date_key,
  d.delivery_status,
  CASE WHEN d.order_id IS NULL THEN 1 ELSE 0 END AS is_orphan_delivery,
  CASE WHEN d.dispatch_date IS NOT NULL AND d.delivery_date IS NULL THEN 1 ELSE 0 END AS is_chronology_invalid
FROM Deliveries d
LEFT JOIN Orders o ON d.order_id = o.order_id;

-- =============================================================================
-- FACT 5: FactReconciliation (1 row per reconciliation issue across all 6 scenarios = 30 rows)
-- =============================================================================
CREATE OR REPLACE VIEW vw_bi_fact_reconciliation AS
WITH item_expected AS (
  SELECT
    order_id,
    CASE
      WHEN COUNT(*) = 0 THEN NULL
      WHEN SUM(CASE WHEN quantity IS NULL OR unit_price IS NULL THEN 1 ELSE 0 END) > 0 THEN NULL
      ELSE ROUND(SUM(quantity * unit_price), 2)
    END AS expected_order_amount
  FROM Order_Items
  GROUP BY order_id
),
pay_agg AS (
  SELECT
    order_id,
    COUNT(*) AS payment_count,
    GROUP_CONCAT(DISTINCT payment_status ORDER BY payment_status SEPARATOR '|') AS payment_statuses,
    GROUP_CONCAT(DISTINCT payment_id ORDER BY payment_id SEPARATOR '|') AS payment_ids,
    SUM(CASE WHEN payment_status = 'successful' THEN 1 ELSE 0 END) AS successful_count,
    SUM(CASE WHEN payment_status = 'successful' AND payment_amount IS NULL THEN 1 ELSE 0 END) AS successful_null_amt_count,
    ROUND(SUM(CASE WHEN payment_status = 'successful' THEN COALESCE(payment_amount, 0) ELSE 0 END), 2) AS successful_paid_amount
  FROM Payments
  WHERE order_id IS NOT NULL
  GROUP BY order_id
),
delv_agg AS (
  SELECT
    order_id,
    COUNT(*) AS delivery_count,
    GROUP_CONCAT(DISTINCT delivery_status ORDER BY delivery_status SEPARATOR '|') AS delivery_statuses,
    GROUP_CONCAT(DISTINCT delivery_id ORDER BY delivery_id SEPARATOR '|') AS delivery_ids,
    SUM(CASE WHEN delivery_status = 'delivered' THEN 1 ELSE 0 END) AS delivered_count,
    GROUP_CONCAT(DISTINCT CASE WHEN delivery_status = 'delivered' THEN delivery_id END ORDER BY delivery_id SEPARATOR '|') AS delivered_ids
  FROM Deliveries
  WHERE order_id IS NOT NULL
  GROUP BY order_id
),
all_issues AS (
  -- Scenario 1: ORDER_WITHOUT_PAYMENT
  SELECT
    1 AS scenario_rank,
    o.order_id,
    o.source_order_id AS order_reference_raw,
    o.source_system,
    COALESCE(o.customer_id, 'UNKNOWN') AS customer_key,
    o.order_date,
    'ORDER_WITHOUT_PAYMENT' AS issue_type,
    'HIGH' AS severity,
    o.order_status,
    'NO_PAYMENT_RECORD' AS payment_status,
    COALESCE(da.delivery_statuses, 'NO_DELIVERY_RECORD') AS delivery_status,
    ie.expected_order_amount AS expected_amount,
    CAST(0.00 AS DECIMAL(14,2)) AS actual_payment_amount,
    ie.expected_order_amount AS difference_amount,
    '' AS payment_id,
    COALESCE(da.delivery_ids, '') AS delivery_id,
    'Verify payment gateway logs or initiate follow-up payment collection' AS recommended_action
  FROM Orders o
  LEFT JOIN item_expected ie ON o.order_id = ie.order_id
  LEFT JOIN delv_agg da ON o.order_id = da.order_id
  WHERE NOT EXISTS (SELECT 1 FROM Payments p WHERE p.order_id = o.order_id)

  UNION ALL

  -- Scenario 2: PAYMENT_WITHOUT_ORDER
  SELECT
    2 AS scenario_rank,
    CAST(NULL AS CHAR(40)) AS order_id,
    p.order_reference_raw,
    CASE
      WHEN UPPER(p.order_reference_raw) LIKE 'WEB%' THEN 'website'
      WHEN UPPER(p.order_reference_raw) LIKE 'MOB%' THEN 'mobile'
      ELSE 'unknown'
    END AS source_system,
    'UNKNOWN' AS customer_key,
    p.payment_date AS order_date,
    'PAYMENT_WITHOUT_ORDER' AS issue_type,
    'CRITICAL' AS severity,
    'NO_ORDER_RECORD' AS order_status,
    p.payment_status,
    'UNKNOWN' AS delivery_status,
    CAST(NULL AS DECIMAL(14,2)) AS expected_amount,
    p.payment_amount AS actual_payment_amount,
    CASE WHEN p.payment_amount IS NOT NULL THEN -p.payment_amount ELSE NULL END AS difference_amount,
    p.payment_id,
    '' AS delivery_id,
    'Investigate orphan payment reference and link valid order or initiate refund' AS recommended_action
  FROM Payments p
  LEFT JOIN Orders o ON p.order_id = o.order_id
  WHERE o.order_id IS NULL

  UNION ALL

  -- Scenario 3: PAYMENT_AMOUNT_MISMATCH
  SELECT
    3 AS scenario_rank,
    o.order_id,
    o.source_order_id AS order_reference_raw,
    o.source_system,
    COALESCE(o.customer_id, 'UNKNOWN') AS customer_key,
    o.order_date,
    'PAYMENT_AMOUNT_MISMATCH' AS issue_type,
    'HIGH' AS severity,
    o.order_status,
    pa.payment_statuses AS payment_status,
    COALESCE(da.delivery_statuses, 'NO_DELIVERY_RECORD') AS delivery_status,
    ie.expected_order_amount AS expected_amount,
    pa.successful_paid_amount AS actual_payment_amount,
    ROUND(ie.expected_order_amount - pa.successful_paid_amount, 2) AS difference_amount,
    pa.payment_ids AS payment_id,
    COALESCE(da.delivery_ids, '') AS delivery_id,
    'Audit partial payment, promo discrepancy, or gateway settlement shortfall' AS recommended_action
  FROM Orders o
  JOIN item_expected ie ON o.order_id = ie.order_id
  JOIN pay_agg pa ON o.order_id = pa.order_id
  LEFT JOIN delv_agg da ON o.order_id = da.order_id
  WHERE ie.expected_order_amount IS NOT NULL
    AND pa.successful_count > 0
    AND pa.successful_null_amt_count = 0
    AND ABS(ie.expected_order_amount - pa.successful_paid_amount) > 0.01

  UNION ALL

  -- Scenario 4: CANCELLED_WITH_SUCCESSFUL_PAYMENT
  SELECT
    4 AS scenario_rank,
    o.order_id,
    o.source_order_id AS order_reference_raw,
    o.source_system,
    COALESCE(o.customer_id, 'UNKNOWN') AS customer_key,
    o.order_date,
    'CANCELLED_WITH_SUCCESSFUL_PAYMENT' AS issue_type,
    'CRITICAL' AS severity,
    o.order_status,
    pa.payment_statuses AS payment_status,
    COALESCE(da.delivery_statuses, 'NO_DELIVERY_RECORD') AS delivery_status,
    ie.expected_order_amount AS expected_amount,
    pa.successful_paid_amount AS actual_payment_amount,
    CASE WHEN ie.expected_order_amount IS NOT NULL THEN ROUND(ie.expected_order_amount - pa.successful_paid_amount, 2) ELSE NULL END AS difference_amount,
    pa.payment_ids AS payment_id,
    COALESCE(da.delivery_ids, '') AS delivery_id,
    'Trigger customer refund workflow and verify cancellation settlement status' AS recommended_action
  FROM Orders o
  JOIN pay_agg pa ON o.order_id = pa.order_id
  LEFT JOIN item_expected ie ON o.order_id = ie.order_id
  LEFT JOIN delv_agg da ON o.order_id = da.order_id
  WHERE o.order_status = 'cancelled'
    AND pa.successful_count > 0

  UNION ALL

  -- Scenario 5: PAID_WITHOUT_DELIVERY
  SELECT
    5 AS scenario_rank,
    o.order_id,
    o.source_order_id AS order_reference_raw,
    o.source_system,
    COALESCE(o.customer_id, 'UNKNOWN') AS customer_key,
    o.order_date,
    'PAID_WITHOUT_DELIVERY' AS issue_type,
    'HIGH' AS severity,
    o.order_status,
    pa.payment_statuses AS payment_status,
    'NO_DELIVERY_RECORD' AS delivery_status,
    ie.expected_order_amount AS expected_amount,
    pa.successful_paid_amount AS actual_payment_amount,
    CASE WHEN ie.expected_order_amount IS NOT NULL THEN ROUND(ie.expected_order_amount - pa.successful_paid_amount, 2) ELSE NULL END AS difference_amount,
    pa.payment_ids AS payment_id,
    '' AS delivery_id,
    'Escalate fulfillment team to create shipment/tracking or verify delivery sync' AS recommended_action
  FROM Orders o
  JOIN pay_agg pa ON o.order_id = pa.order_id
  LEFT JOIN item_expected ie ON o.order_id = ie.order_id
  WHERE pa.successful_count > 0
    AND NOT EXISTS (SELECT 1 FROM Deliveries d WHERE d.order_id = o.order_id)

  UNION ALL

  -- Scenario 6: CANCELLED_ORDER_MARKED_DELIVERED
  SELECT
    6 AS scenario_rank,
    o.order_id,
    o.source_order_id AS order_reference_raw,
    o.source_system,
    COALESCE(o.customer_id, 'UNKNOWN') AS customer_key,
    o.order_date,
    'CANCELLED_ORDER_MARKED_DELIVERED' AS issue_type,
    'CRITICAL' AS severity,
    o.order_status,
    COALESCE(pa.payment_statuses, 'NO_PAYMENT_RECORD') AS payment_status,
    'delivered' AS delivery_status,
    ie.expected_order_amount AS expected_amount,
    COALESCE(pa.successful_paid_amount, 0.00) AS actual_payment_amount,
    CASE WHEN ie.expected_order_amount IS NOT NULL THEN ROUND(ie.expected_order_amount - COALESCE(pa.successful_paid_amount, 0.00), 2) ELSE NULL END AS difference_amount,
    COALESCE(pa.payment_ids, '') AS payment_id,
    da.delivered_ids AS delivery_id,
    'Audit courier proof of delivery vs cancellation timestamp; initiate reverse pickup or status correction' AS recommended_action
  FROM Orders o
  JOIN delv_agg da ON o.order_id = da.order_id
  LEFT JOIN item_expected ie ON o.order_id = ie.order_id
  LEFT JOIN pay_agg pa ON o.order_id = pa.order_id
  WHERE o.order_status = 'cancelled'
    AND da.delivered_count > 0
)
SELECT
  CONCAT('REC-', LPAD(ROW_NUMBER() OVER (ORDER BY scenario_rank, COALESCE(order_id, ''), payment_id, delivery_id), 3, '0')) AS issue_id,
  order_id,
  order_reference_raw,
  source_system,
  customer_key,
  order_date,
  CAST(DATE_FORMAT(order_date, '%Y%m%d') AS SIGNED) AS order_date_key,
  issue_type,
  severity,
  order_status,
  payment_status,
  delivery_status,
  expected_amount,
  actual_payment_amount,
  difference_amount,
  ABS(difference_amount) AS abs_difference_amount,
  payment_id,
  delivery_id,
  recommended_action
FROM all_issues
ORDER BY scenario_rank, COALESCE(order_id, ''), payment_id, delivery_id;
