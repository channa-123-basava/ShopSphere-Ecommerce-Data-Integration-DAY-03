-- ShopSphere Member 5: Complete Business Analytics SQL Views & Queries
-- Database: ShopSphere_Ecommerce_DB (MySQL 8.0)
-- Covers all 17 required business reports with pre-aggregated CTEs/views to avoid join fan-out.
-- Preserves all 6 core base tables untouched.

USE ShopSphere_Ecommerce_DB;

-- Reusable order-grain pre-aggregation view (1 row per Order -> zero fan-out)
CREATE OR REPLACE VIEW vw_bi_order_financials AS
WITH item_agg AS (
  SELECT
    order_id,
    COUNT(*) AS item_line_count,
    COALESCE(SUM(quantity), 0) AS total_units,
    SUM(line_amount) AS gross_order_value_inr
  FROM Order_Items
  GROUP BY order_id
),
pay_agg AS (
  SELECT
    order_id,
    COUNT(*) AS payment_txn_count,
    SUM(CASE WHEN payment_status = 'successful' THEN COALESCE(payment_amount, 0) ELSE 0 END) AS successful_paid_inr,
    SUM(CASE WHEN payment_status = 'refunded' THEN COALESCE(payment_amount, 0) ELSE 0 END) AS refunded_inr,
    SUM(CASE WHEN payment_status = 'pending' THEN COALESCE(payment_amount, 0) ELSE 0 END) AS pending_payment_inr,
    SUM(CASE WHEN payment_status = 'failed' THEN 1 ELSE 0 END) AS failed_txn_count,
    GROUP_CONCAT(DISTINCT payment_status ORDER BY payment_status) AS payment_statuses,
    GROUP_CONCAT(DISTINCT payment_method ORDER BY payment_method) AS payment_methods,
    MAX(payment_date) AS latest_payment_date
  FROM Payments
  WHERE order_id IS NOT NULL
  GROUP BY order_id
),
delv_agg AS (
  SELECT
    order_id,
    COUNT(*) AS delivery_txn_count,
    GROUP_CONCAT(DISTINCT delivery_status ORDER BY delivery_status) AS delivery_statuses,
    GROUP_CONCAT(DISTINCT courier_partner ORDER BY courier_partner) AS courier_partners,
    MIN(dispatch_date) AS first_dispatch_date,
    MAX(delivery_date) AS latest_delivery_date
  FROM Deliveries
  WHERE order_id IS NOT NULL
  GROUP BY order_id
)
SELECT
  o.order_id,
  o.source_order_id,
  o.customer_id,
  o.source_system,
  o.order_date,
  DATE_FORMAT(o.order_date, '%Y-%m') AS order_month,
  o.order_status,
  o.total_amount AS order_total_amount_inr,
  COALESCE(ia.item_line_count, 0) AS item_line_count,
  COALESCE(ia.total_units, 0) AS total_units,
  ia.gross_order_value_inr,
  CASE
    WHEN o.order_status NOT IN ('cancelled', 'returned') THEN COALESCE(ia.gross_order_value_inr, 0)
    ELSE 0.00
  END AS active_order_value_inr,
  COALESCE(pa.payment_txn_count, 0) AS payment_txn_count,
  COALESCE(pa.successful_paid_inr, 0.00) AS successful_paid_inr,
  COALESCE(pa.refunded_inr, 0.00) AS refunded_inr,
  COALESCE(pa.successful_paid_inr, 0.00) - COALESCE(pa.refunded_inr, 0.00) AS net_paid_revenue_inr,
  COALESCE(pa.pending_payment_inr, 0.00) AS pending_payment_inr,
  COALESCE(pa.failed_txn_count, 0) AS failed_txn_count,
  COALESCE(pa.payment_statuses, 'NO_PAYMENT_RECORD') AS payment_statuses,
  pa.payment_methods,
  pa.latest_payment_date,
  COALESCE(da.delivery_txn_count, 0) AS delivery_txn_count,
  COALESCE(da.delivery_statuses, 'NO_DELIVERY_RECORD') AS delivery_statuses,
  da.courier_partners,
  da.first_dispatch_date,
  da.latest_delivery_date
FROM Orders o
LEFT JOIN item_agg ia ON o.order_id = ia.order_id
LEFT JOIN pay_agg pa ON o.order_id = pa.order_id
LEFT JOIN delv_agg da ON o.order_id = da.order_id;

-- REPORT 01-03: Consolidated Sales Summary (Website vs Mobile vs Overall)
CREATE OR REPLACE VIEW vw_report_sales_summary AS
SELECT
  'ALL' AS scope,
  COUNT(DISTINCT order_id) AS total_orders,
  CAST(SUM(CASE WHEN source_system = 'website' THEN 1 ELSE 0 END) AS SIGNED) AS website_orders,
  CAST(SUM(CASE WHEN source_system = 'mobile' THEN 1 ELSE 0 END) AS SIGNED) AS mobile_orders,
  COUNT(DISTINCT customer_id) AS unique_known_customers,
  ROUND(SUM(COALESCE(gross_order_value_inr, 0)), 2) AS gross_order_value_inr,
  ROUND(SUM(active_order_value_inr), 2) AS active_order_value_inr,
  ROUND(SUM(successful_paid_inr), 2) AS order_linked_successful_paid_inr,
  ROUND(SUM(refunded_inr), 2) AS refunded_amount_inr,
  ROUND(SUM(net_paid_revenue_inr), 2) AS net_paid_revenue_inr,
  ROUND(SUM(COALESCE(gross_order_value_inr, 0)) / NULLIF(COUNT(DISTINCT order_id), 0), 2) AS average_order_value_inr
FROM vw_bi_order_financials;

-- REPORT 04: Sales by Source System
CREATE OR REPLACE VIEW vw_report_sales_by_source AS
SELECT
  source_system,
  COUNT(DISTINCT order_id) AS total_orders,
  CAST(SUM(CASE WHEN order_status = 'delivered' THEN 1 ELSE 0 END) AS SIGNED) AS delivered_orders,
  CAST(SUM(CASE WHEN order_status = 'cancelled' THEN 1 ELSE 0 END) AS SIGNED) AS cancelled_orders,
  CAST(SUM(CASE WHEN order_status = 'returned' THEN 1 ELSE 0 END) AS SIGNED) AS returned_orders,
  CAST(COALESCE(SUM(total_units), 0) AS SIGNED) AS total_units,
  ROUND(SUM(COALESCE(gross_order_value_inr, 0)), 2) AS gross_order_value_inr,
  ROUND(SUM(active_order_value_inr), 2) AS active_order_value_inr,
  ROUND(SUM(successful_paid_inr), 2) AS successful_paid_inr,
  ROUND(SUM(refunded_inr), 2) AS refunded_inr,
  ROUND(SUM(net_paid_revenue_inr), 2) AS net_paid_revenue_inr,
  ROUND(SUM(COALESCE(gross_order_value_inr, 0)) / NULLIF(COUNT(DISTINCT order_id), 0), 2) AS average_order_value_inr
FROM vw_bi_order_financials
GROUP BY source_system
ORDER BY gross_order_value_inr DESC;

-- REPORT 05: Sales by Product Category
CREATE OR REPLACE VIEW vw_report_sales_by_category AS
SELECT
  COALESCE(p.category, 'Unmapped Product') AS category,
  COUNT(DISTINCT oi.order_id) AS distinct_orders,
  CAST(COALESCE(SUM(oi.quantity), 0) AS SIGNED) AS total_units_sold,
  ROUND(COALESCE(SUM(oi.line_amount), 0), 2) AS gross_sales_inr,
  ROUND(COALESCE(SUM(CASE WHEN o.order_status NOT IN ('cancelled', 'returned') THEN oi.line_amount ELSE 0 END), 0), 2) AS active_sales_inr
FROM Order_Items oi
JOIN Orders o ON oi.order_id = o.order_id
LEFT JOIN Products p ON oi.product_id = p.product_id
GROUP BY COALESCE(p.category, 'Unmapped Product')
ORDER BY gross_sales_inr DESC;

-- REPORT 06: Top 10 Selling Products (by Gross Sales INR, tie-broken by Units Sold)
CREATE OR REPLACE VIEW vw_report_top_products AS
SELECT
  p.product_id,
  p.product_name,
  p.category,
  p.brand,
  p.unit_price AS catalog_unit_price_inr,
  p.stock_quantity,
  COUNT(DISTINCT oi.order_id) AS distinct_orders,
  CAST(COALESCE(SUM(oi.quantity), 0) AS SIGNED) AS total_units_sold,
  ROUND(COALESCE(SUM(oi.line_amount), 0), 2) AS total_sales_inr
FROM Products p
JOIN Order_Items oi ON p.product_id = oi.product_id
GROUP BY p.product_id, p.product_name, p.category, p.brand, p.unit_price, p.stock_quantity
ORDER BY total_sales_inr DESC, total_units_sold DESC
LIMIT 10;

-- REPORT 07: Top 10 Customers by Purchase Value
CREATE OR REPLACE VIEW vw_report_top_customers AS
SELECT
  c.customer_id,
  c.customer_name,
  COALESCE(c.city, 'Unknown') AS city,
  COUNT(DISTINCT o.order_id) AS total_orders,
  CAST(COALESCE(SUM(o.total_units), 0) AS SIGNED) AS total_units,
  ROUND(SUM(COALESCE(o.gross_order_value_inr, 0)), 2) AS total_purchase_value_inr,
  ROUND(SUM(o.net_paid_revenue_inr), 2) AS net_paid_revenue_inr
FROM Customers c
JOIN vw_bi_order_financials o ON c.customer_id = o.customer_id
GROUP BY c.customer_id, c.customer_name, COALESCE(c.city, 'Unknown')
ORDER BY total_purchase_value_inr DESC, total_orders DESC
LIMIT 10;

-- REPORT 08: Daily Revenue Trend
CREATE OR REPLACE VIEW vw_report_daily_revenue AS
SELECT
  order_date,
  COUNT(DISTINCT order_id) AS total_orders,
  CAST(SUM(CASE WHEN source_system = 'website' THEN 1 ELSE 0 END) AS SIGNED) AS website_orders,
  CAST(SUM(CASE WHEN source_system = 'mobile' THEN 1 ELSE 0 END) AS SIGNED) AS mobile_orders,
  ROUND(SUM(COALESCE(gross_order_value_inr, 0)), 2) AS gross_order_value_inr,
  ROUND(SUM(active_order_value_inr), 2) AS active_order_value_inr,
  ROUND(SUM(net_paid_revenue_inr), 2) AS net_paid_revenue_inr
FROM vw_bi_order_financials
GROUP BY order_date
ORDER BY order_date;

-- REPORT 09: Monthly Revenue Trend
CREATE OR REPLACE VIEW vw_report_revenue_by_month AS
SELECT
  order_month,
  COUNT(DISTINCT order_id) AS total_orders,
  CAST(SUM(CASE WHEN source_system = 'website' THEN 1 ELSE 0 END) AS SIGNED) AS website_orders,
  CAST(SUM(CASE WHEN source_system = 'mobile' THEN 1 ELSE 0 END) AS SIGNED) AS mobile_orders,
  ROUND(SUM(COALESCE(gross_order_value_inr, 0)), 2) AS gross_order_value_inr,
  ROUND(SUM(active_order_value_inr), 2) AS active_order_value_inr,
  ROUND(SUM(successful_paid_inr), 2) AS successful_paid_inr,
  ROUND(SUM(refunded_inr), 2) AS refunded_inr,
  ROUND(SUM(net_paid_revenue_inr), 2) AS net_paid_revenue_inr
FROM vw_bi_order_financials
GROUP BY order_month
ORDER BY order_month;

-- REPORT 10: Payment Method Summary (Payment transaction grain)
CREATE OR REPLACE VIEW vw_report_payment_summary AS
SELECT
  COALESCE(payment_method, 'Unknown') AS payment_method,
  COUNT(*) AS total_transactions,
  CAST(SUM(CASE WHEN payment_status = 'successful' THEN 1 ELSE 0 END) AS SIGNED) AS successful_count,
  CAST(SUM(CASE WHEN payment_status = 'failed' THEN 1 ELSE 0 END) AS SIGNED) AS failed_count,
  CAST(SUM(CASE WHEN payment_status = 'pending' THEN 1 ELSE 0 END) AS SIGNED) AS pending_count,
  CAST(SUM(CASE WHEN payment_status = 'refunded' THEN 1 ELSE 0 END) AS SIGNED) AS refunded_count,
  ROUND(SUM(CASE WHEN payment_status = 'successful' THEN COALESCE(payment_amount, 0) ELSE 0 END), 2) AS successful_amount_inr,
  ROUND(SUM(CASE WHEN payment_status = 'pending' THEN COALESCE(payment_amount, 0) ELSE 0 END), 2) AS pending_amount_inr,
  ROUND(SUM(CASE WHEN payment_status = 'refunded' THEN COALESCE(payment_amount, 0) ELSE 0 END), 2) AS refunded_amount_inr,
  ROUND(100.0 * SUM(CASE WHEN payment_status = 'successful' THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0), 2) AS success_rate_pct
FROM Payments
GROUP BY COALESCE(payment_method, 'Unknown')
ORDER BY successful_amount_inr DESC, total_transactions DESC;

-- REPORT 11: Failed Payments Report
CREATE OR REPLACE VIEW vw_report_failed_payments AS
SELECT
  p.payment_id,
  p.order_id,
  p.order_reference_raw,
  o.source_system,
  o.customer_id,
  p.payment_date,
  p.payment_method,
  p.payment_amount,
  p.payment_status,
  o.order_status
FROM Payments p
LEFT JOIN Orders o ON p.order_id = o.order_id
WHERE p.payment_status = 'failed'
ORDER BY p.payment_date, p.payment_id;

-- REPORT 12: Order Status Summary
CREATE OR REPLACE VIEW vw_report_order_status_summary AS
SELECT
  order_status,
  COUNT(DISTINCT order_id) AS total_orders,
  ROUND(100.0 * COUNT(DISTINCT order_id) / (SELECT COUNT(DISTINCT order_id) FROM Orders), 2) AS pct_of_orders,
  ROUND(SUM(COALESCE(gross_order_value_inr, 0)), 2) AS gross_order_value_inr,
  ROUND(SUM(net_paid_revenue_inr), 2) AS net_paid_revenue_inr
FROM vw_bi_order_financials
GROUP BY order_status
ORDER BY total_orders DESC;

-- REPORT 13: City-Wise Customer and Sales Summary
CREATE OR REPLACE VIEW vw_report_city_wise_sales AS
SELECT
  COALESCE(c.city, 'Unknown') AS city,
  COUNT(DISTINCT o.order_id) AS total_orders,
  COUNT(DISTINCT o.customer_id) AS unique_customers,
  ROUND(SUM(COALESCE(o.gross_order_value_inr, 0)), 2) AS gross_order_value_inr,
  ROUND(SUM(o.active_order_value_inr), 2) AS active_order_value_inr,
  ROUND(SUM(o.net_paid_revenue_inr), 2) AS net_paid_revenue_inr
FROM vw_bi_order_financials o
LEFT JOIN Customers c ON o.customer_id = c.customer_id
GROUP BY COALESCE(c.city, 'Unknown')
ORDER BY gross_order_value_inr DESC, total_orders DESC;

-- REPORT 14: Repeat Customers (> 1 distinct order, excluding NULL customer_id)
CREATE OR REPLACE VIEW vw_report_repeat_customers AS
SELECT
  c.customer_id,
  c.customer_name,
  COALESCE(c.city, 'Unknown') AS city,
  COUNT(DISTINCT o.order_id) AS order_count,
  CAST(COALESCE(SUM(o.total_units), 0) AS SIGNED) AS total_units,
  ROUND(SUM(COALESCE(o.gross_order_value_inr, 0)), 2) AS total_order_value_inr,
  ROUND(SUM(o.net_paid_revenue_inr), 2) AS net_paid_revenue_inr
FROM Customers c
JOIN vw_bi_order_financials o ON c.customer_id = o.customer_id
GROUP BY c.customer_id, c.customer_name, COALESCE(c.city, 'Unknown')
HAVING COUNT(DISTINCT o.order_id) > 1
ORDER BY order_count DESC, total_order_value_inr DESC;

-- REPORT 15: Delivery Summary (Delivery status distribution + Orders delivered vs returned)
CREATE OR REPLACE VIEW vw_report_delivery_summary AS
SELECT
  'Deliveries.delivery_status' AS dimension_source,
  delivery_status AS status_label,
  COUNT(DISTINCT delivery_id) AS record_count
FROM Deliveries
GROUP BY delivery_status
UNION ALL
SELECT
  'Orders.order_status' AS dimension_source,
  order_status AS status_label,
  COUNT(DISTINCT order_id) AS record_count
FROM Orders
WHERE order_status IN ('delivered', 'returned', 'cancelled', 'shipped', 'processing', 'confirmed', 'placed', 'pending')
GROUP BY order_status;

-- REPORT 16: Low-Stock but High-Sales Products (Configured threshold <= 5 or NULL stock)
CREATE OR REPLACE VIEW vw_report_low_stock_high_sales AS
SELECT
  p.product_id,
  p.product_name,
  p.category,
  p.brand,
  p.stock_quantity,
  CASE
    WHEN p.stock_quantity IS NULL THEN 'CRITICAL_UNKNOWN_STOCK'
    WHEN p.stock_quantity <= 5 THEN 'HIGH_LOW_STOCK'
    ELSE 'NORMAL'
  END AS stock_risk,
  CAST(COALESCE(SUM(oi.quantity), 0) AS SIGNED) AS total_units_sold,
  ROUND(COALESCE(SUM(oi.line_amount), 0), 2) AS total_sales_inr
FROM Products p
LEFT JOIN Order_Items oi ON p.product_id = oi.product_id
WHERE p.stock_quantity IS NULL OR p.stock_quantity <= 5
GROUP BY p.product_id, p.product_name, p.category, p.brand, p.stock_quantity
ORDER BY p.stock_quantity IS NULL DESC, p.stock_quantity ASC, total_sales_inr DESC;

-- REPORT 17: Payment Amount Mismatch Analysis
CREATE OR REPLACE VIEW vw_report_payment_mismatch_analysis AS
SELECT
  o.order_id,
  o.source_system,
  o.order_date,
  o.order_status,
  o.order_total_amount_inr AS expected_order_amount_inr,
  o.successful_paid_inr AS successful_payment_amount_inr,
  ROUND(o.order_total_amount_inr - o.successful_paid_inr, 2) AS difference_inr,
  o.payment_methods,
  o.delivery_statuses
FROM vw_bi_order_financials o
WHERE o.order_total_amount_inr IS NOT NULL
  AND o.successful_paid_inr > 0
  AND ABS(o.order_total_amount_inr - o.successful_paid_inr) > 0.01
ORDER BY ABS(o.order_total_amount_inr - o.successful_paid_inr) DESC, o.order_id;
