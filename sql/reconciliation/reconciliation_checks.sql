-- ShopSphere Member 5: Order Reconciliation Engine SQL Checks
-- Database: ShopSphere_Ecommerce_DB (MySQL 8.0)
-- Implements all six mandatory reconciliation scenarios with fan-out-safe pre-aggregation.
-- Note: Expected Order Amount is derived from Order_Items (quantity * unit_price).
--       Mismatch threshold = ABS(expected_order_amount - total_successful_payment) > 0.01 INR.
--       Unknown/NULL expected amounts are never flagged as numeric amount mismatches.

USE ShopSphere_Ecommerce_DB;

-- =============================================================================
-- DIAGNOSTIC BREAKDOWN: Payment Coverage Status per Order (Distinguishes
-- missing payment records from failed, pending, and refunded transactions)
-- =============================================================================
SELECT
  o.order_id,
  o.source_system,
  o.order_status,
  o.total_amount AS expected_amount,
  COALESCE(p.payment_count, 0) AS payment_record_count,
  COALESCE(p.successful_count, 0) AS successful_payment_count,
  COALESCE(p.failed_count, 0) AS failed_payment_count,
  COALESCE(p.pending_count, 0) AS pending_payment_count,
  COALESCE(p.refunded_count, 0) AS refunded_payment_count,
  CASE
    WHEN COALESCE(p.payment_count, 0) = 0 THEN 'NO_PAYMENT_RECORD'
    WHEN COALESCE(p.successful_count, 0) > 0 THEN 'HAS_SUCCESSFUL_PAYMENT'
    WHEN COALESCE(p.failed_count, 0) > 0 THEN 'FAILED_PAYMENT_ONLY'
    WHEN COALESCE(p.pending_count, 0) > 0 THEN 'PENDING_PAYMENT_ONLY'
    WHEN COALESCE(p.refunded_count, 0) > 0 THEN 'REFUNDED_PAYMENT_ONLY'
    ELSE 'OTHER_NON_SUCCESSFUL'
  END AS payment_coverage_classification
FROM Orders o
LEFT JOIN (
  SELECT
    order_id,
    COUNT(*) AS payment_count,
    SUM(CASE WHEN payment_status = 'successful' THEN 1 ELSE 0 END) AS successful_count,
    SUM(CASE WHEN payment_status = 'failed' THEN 1 ELSE 0 END) AS failed_count,
    SUM(CASE WHEN payment_status = 'pending' THEN 1 ELSE 0 END) AS pending_count,
    SUM(CASE WHEN payment_status = 'refunded' THEN 1 ELSE 0 END) AS refunded_count
  FROM Payments
  WHERE order_id IS NOT NULL
  GROUP BY order_id
) p ON o.order_id = p.order_id
ORDER BY o.order_id;

-- =============================================================================
-- SCENARIO 1: ORDER_WITHOUT_PAYMENT (Orders with zero rows in Payments)
-- =============================================================================
SELECT
  o.order_id,
  o.source_system,
  'ORDER_WITHOUT_PAYMENT' AS issue_type,
  o.order_status,
  'NO_PAYMENT_RECORD' AS payment_status,
  COALESCE(d.delivery_status, 'NO_DELIVERY_RECORD') AS delivery_status,
  o.total_amount AS expected_amount,
  CAST(0.00 AS DECIMAL(14,2)) AS actual_payment_amount,
  o.total_amount AS difference_amount,
  'Verify payment gateway logs or initiate follow-up payment collection' AS recommended_action
FROM Orders o
LEFT JOIN (
  SELECT order_id, GROUP_CONCAT(DISTINCT delivery_status ORDER BY delivery_status) AS delivery_status
  FROM Deliveries
  WHERE order_id IS NOT NULL
  GROUP BY order_id
) d ON o.order_id = d.order_id
WHERE NOT EXISTS (
  SELECT 1 FROM Payments p WHERE p.order_id = o.order_id
)
ORDER BY o.order_id;

-- =============================================================================
-- SCENARIO 2: PAYMENT_WITHOUT_ORDER (Orphan payments without a valid Orders match)
-- =============================================================================
SELECT
  p.payment_id,
  p.order_id,
  p.order_reference_raw,
  CASE
    WHEN UPPER(p.order_reference_raw) LIKE 'WEB%' THEN 'website'
    WHEN UPPER(p.order_reference_raw) LIKE 'MOB%' THEN 'mobile'
    ELSE 'unknown'
  END AS source_system,
  'PAYMENT_WITHOUT_ORDER' AS issue_type,
  'NO_ORDER_RECORD' AS order_status,
  p.payment_status,
  'UNKNOWN' AS delivery_status,
  CAST(NULL AS DECIMAL(14,2)) AS expected_amount,
  p.payment_amount AS actual_payment_amount,
  CASE
    WHEN p.payment_amount IS NOT NULL THEN -p.payment_amount
    ELSE NULL
  END AS difference_amount,
  'Investigate orphan payment reference and link valid order or initiate refund' AS recommended_action
FROM Payments p
LEFT JOIN Orders o ON p.order_id = o.order_id
WHERE o.order_id IS NULL
ORDER BY p.payment_id;

-- =============================================================================
-- SCENARIO 3: PAYMENT_AMOUNT_MISMATCH (ABS(Expected - Successful Paid) > 0.01)
-- Expected Order Amount = SUM(Order_Items.quantity * Order_Items.unit_price)
-- Excludes orders with unknown/invalid expected amount or zero successful payments.
-- =============================================================================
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
pay_success AS (
  SELECT
    order_id,
    ROUND(SUM(payment_amount), 2) AS total_successful_payment,
    GROUP_CONCAT(DISTINCT payment_status ORDER BY payment_status) AS payment_status
  FROM Payments
  WHERE order_id IS NOT NULL
    AND payment_status = 'successful'
    AND payment_amount IS NOT NULL
  GROUP BY order_id
)
SELECT
  o.order_id,
  o.source_system,
  'PAYMENT_AMOUNT_MISMATCH' AS issue_type,
  o.order_status,
  ps.payment_status,
  COALESCE(d.delivery_status, 'NO_DELIVERY_RECORD') AS delivery_status,
  ie.expected_order_amount AS expected_amount,
  ps.total_successful_payment AS actual_payment_amount,
  ROUND(ie.expected_order_amount - ps.total_successful_payment, 2) AS difference_amount,
  'Audit partial payment, promo discrepancy, or gateway settlement shortfall' AS recommended_action
FROM Orders o
JOIN item_expected ie ON o.order_id = ie.order_id
JOIN pay_success ps ON o.order_id = ps.order_id
LEFT JOIN (
  SELECT order_id, GROUP_CONCAT(DISTINCT delivery_status ORDER BY delivery_status) AS delivery_status
  FROM Deliveries
  WHERE order_id IS NOT NULL
  GROUP BY order_id
) d ON o.order_id = d.order_id
WHERE ie.expected_order_amount IS NOT NULL
  AND ABS(ie.expected_order_amount - ps.total_successful_payment) > 0.01
ORDER BY ABS(ie.expected_order_amount - ps.total_successful_payment) DESC, o.order_id;

-- =============================================================================
-- SCENARIO 4: CANCELLED_WITH_SUCCESSFUL_PAYMENT
-- =============================================================================
WITH pay_success AS (
  SELECT
    order_id,
    ROUND(SUM(COALESCE(payment_amount, 0)), 2) AS total_successful_payment,
    GROUP_CONCAT(DISTINCT payment_id ORDER BY payment_id) AS payment_ids
  FROM Payments
  WHERE order_id IS NOT NULL AND payment_status = 'successful'
  GROUP BY order_id
)
SELECT
  o.order_id,
  o.source_system,
  'CANCELLED_WITH_SUCCESSFUL_PAYMENT' AS issue_type,
  o.order_status,
  'successful' AS payment_status,
  COALESCE(d.delivery_status, 'NO_DELIVERY_RECORD') AS delivery_status,
  o.total_amount AS expected_amount,
  ps.total_successful_payment AS actual_payment_amount,
  CASE
    WHEN o.total_amount IS NOT NULL THEN ROUND(o.total_amount - ps.total_successful_payment, 2)
    ELSE NULL
  END AS difference_amount,
  ps.payment_ids,
  'Trigger customer refund workflow and verify cancellation settlement status' AS recommended_action
FROM Orders o
JOIN pay_success ps ON o.order_id = ps.order_id
LEFT JOIN (
  SELECT order_id, GROUP_CONCAT(DISTINCT delivery_status ORDER BY delivery_status) AS delivery_status
  FROM Deliveries
  WHERE order_id IS NOT NULL
  GROUP BY order_id
) d ON o.order_id = d.order_id
WHERE o.order_status = 'cancelled'
ORDER BY o.order_id;

-- =============================================================================
-- SCENARIO 5: PAID_WITHOUT_DELIVERY (Successful payment exists, no Deliveries row)
-- =============================================================================
WITH pay_success AS (
  SELECT
    order_id,
    ROUND(SUM(COALESCE(payment_amount, 0)), 2) AS total_successful_payment,
    GROUP_CONCAT(DISTINCT payment_id ORDER BY payment_id) AS payment_ids
  FROM Payments
  WHERE order_id IS NOT NULL AND payment_status = 'successful'
  GROUP BY order_id
)
SELECT
  o.order_id,
  o.source_system,
  'PAID_WITHOUT_DELIVERY' AS issue_type,
  o.order_status,
  'successful' AS payment_status,
  'NO_DELIVERY_RECORD' AS delivery_status,
  o.total_amount AS expected_amount,
  ps.total_successful_payment AS actual_payment_amount,
  CASE
    WHEN o.total_amount IS NOT NULL THEN ROUND(o.total_amount - ps.total_successful_payment, 2)
    ELSE NULL
  END AS difference_amount,
  ps.payment_ids,
  'Escalate fulfillment team to create shipment/tracking or verify delivery sync' AS recommended_action
FROM Orders o
JOIN pay_success ps ON o.order_id = ps.order_id
WHERE NOT EXISTS (
  SELECT 1 FROM Deliveries d WHERE d.order_id = o.order_id
)
ORDER BY o.order_id;

-- =============================================================================
-- SCENARIO 6: CANCELLED_ORDER_MARKED_DELIVERED
-- =============================================================================
WITH pay_agg AS (
  SELECT
    order_id,
    GROUP_CONCAT(DISTINCT payment_status ORDER BY payment_status) AS payment_status,
    ROUND(SUM(CASE WHEN payment_status = 'successful' THEN COALESCE(payment_amount, 0) ELSE 0 END), 2) AS total_successful_payment
  FROM Payments
  WHERE order_id IS NOT NULL
  GROUP BY order_id
)
SELECT
  o.order_id,
  o.source_system,
  'CANCELLED_ORDER_MARKED_DELIVERED' AS issue_type,
  o.order_status,
  COALESCE(pa.payment_status, 'NO_PAYMENT_RECORD') AS payment_status,
  d.delivery_status,
  o.total_amount AS expected_amount,
  COALESCE(pa.total_successful_payment, 0.00) AS actual_payment_amount,
  CASE
    WHEN o.total_amount IS NOT NULL THEN ROUND(o.total_amount - COALESCE(pa.total_successful_payment, 0.00), 2)
    ELSE NULL
  END AS difference_amount,
  d.delivery_id,
  d.courier_partner,
  d.delivery_date,
  'Audit courier proof of delivery vs cancellation timestamp; initiate reverse pickup or correct status' AS recommended_action
FROM Orders o
JOIN Deliveries d ON o.order_id = d.order_id
LEFT JOIN pay_agg pa ON o.order_id = pa.order_id
WHERE o.order_status = 'cancelled'
  AND d.delivery_status = 'delivered'
ORDER BY o.order_id, d.delivery_id;
