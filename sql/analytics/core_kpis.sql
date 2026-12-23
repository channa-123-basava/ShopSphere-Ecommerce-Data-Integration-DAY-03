-- ShopSphere Core SQL Business & Analytical Queries (Prepared for Member 5)
-- Database: ShopSphere_Ecommerce_DB (MySQL 8.0)
-- Definitions match config/project_contract.yaml & One_Plan Table 10:
--   * Total Orders: COUNT(DISTINCT Orders.order_id) including cancelled/returned
--   * Gross Order Value: SUM(Order_Items.line_amount)
--   * Net Paid Revenue (INR): SUM(successful payment_amount) - SUM(refunded payment_amount)
--   * Low Stock Threshold: stock_quantity <= 5

USE ShopSphere_Ecommerce_DB;

-- QUERY 01: Total website orders
SELECT
  COUNT(DISTINCT order_id) AS total_website_orders,
  SUM(CASE WHEN order_status = 'delivered' THEN 1 ELSE 0 END) AS delivered_orders,
  SUM(CASE WHEN order_status = 'cancelled' THEN 1 ELSE 0 END) AS cancelled_orders,
  SUM(CASE WHEN order_status = 'returned' THEN 1 ELSE 0 END) AS returned_orders
FROM Orders
WHERE source_system = 'website';

-- QUERY 02: Total mobile orders
SELECT
  COUNT(DISTINCT order_id) AS total_mobile_orders,
  SUM(CASE WHEN order_status = 'delivered' THEN 1 ELSE 0 END) AS delivered_orders,
  SUM(CASE WHEN order_status = 'cancelled' THEN 1 ELSE 0 END) AS cancelled_orders,
  SUM(CASE WHEN order_status = 'returned' THEN 1 ELSE 0 END) AS returned_orders
FROM Orders
WHERE source_system = 'mobile';

-- QUERY 03: Total orders (overall + by status)
SELECT
  COALESCE(order_status, 'ALL') AS order_status,
  COUNT(DISTINCT order_id) AS total_orders
FROM Orders
GROUP BY order_status WITH ROLLUP;

-- QUERY 04: Revenue by month (pre-aggregated per order to avoid item/payment fan-out)
WITH order_items_agg AS (
  SELECT order_id, SUM(line_amount) AS gross_order_value
  FROM Order_Items
  GROUP BY order_id
),
order_payments_agg AS (
  SELECT
    order_id,
    SUM(CASE WHEN payment_status = 'successful' THEN COALESCE(payment_amount, 0) ELSE 0 END) AS successful_paid,
    SUM(CASE WHEN payment_status = 'refunded' THEN COALESCE(payment_amount, 0) ELSE 0 END) AS refunded_amount
  FROM Payments
  WHERE order_id IS NOT NULL
  GROUP BY order_id
)
SELECT
  DATE_FORMAT(o.order_date, '%Y-%m') AS order_month,
  COUNT(DISTINCT o.order_id) AS total_orders,
  ROUND(SUM(COALESCE(oi.gross_order_value, 0)), 2) AS gross_order_value_inr,
  ROUND(SUM(COALESCE(op.successful_paid, 0) - COALESCE(op.refunded_amount, 0)), 2) AS net_paid_revenue_inr
FROM Orders o
LEFT JOIN order_items_agg oi ON o.order_id = oi.order_id
LEFT JOIN order_payments_agg op ON o.order_id = op.order_id
GROUP BY DATE_FORMAT(o.order_date, '%Y-%m')
ORDER BY order_month;

-- QUERY 05: Revenue by source system
WITH order_items_agg AS (
  SELECT order_id, SUM(line_amount) AS gross_order_value
  FROM Order_Items
  GROUP BY order_id
),
order_payments_agg AS (
  SELECT
    order_id,
    SUM(CASE WHEN payment_status = 'successful' THEN COALESCE(payment_amount, 0) ELSE 0 END) AS successful_paid,
    SUM(CASE WHEN payment_status = 'refunded' THEN COALESCE(payment_amount, 0) ELSE 0 END) AS refunded_amount
  FROM Payments
  WHERE order_id IS NOT NULL
  GROUP BY order_id
)
SELECT
  o.source_system,
  COUNT(DISTINCT o.order_id) AS total_orders,
  ROUND(SUM(COALESCE(oi.gross_order_value, 0)), 2) AS gross_order_value_inr,
  ROUND(SUM(COALESCE(op.successful_paid, 0) - COALESCE(op.refunded_amount, 0)), 2) AS net_paid_revenue_inr
FROM Orders o
LEFT JOIN order_items_agg oi ON o.order_id = oi.order_id
LEFT JOIN order_payments_agg op ON o.order_id = op.order_id
GROUP BY o.source_system
ORDER BY net_paid_revenue_inr DESC;

-- QUERY 06: Sales by product category
SELECT
  COALESCE(p.category, 'Unmapped Product') AS category,
  COUNT(DISTINCT oi.order_id) AS distinct_orders,
  COALESCE(SUM(oi.quantity), 0) AS total_units_sold,
  ROUND(COALESCE(SUM(oi.line_amount), 0), 2) AS gross_sales_inr
FROM Order_Items oi
LEFT JOIN Products p ON oi.product_id = p.product_id
GROUP BY COALESCE(p.category, 'Unmapped Product')
ORDER BY gross_sales_inr DESC;

-- QUERY 07: Top 10 selling products (ranked by gross sales value INR, tie-break units sold)
SELECT
  p.product_id,
  p.product_name,
  p.category,
  p.brand,
  SUM(oi.quantity) AS total_units_sold,
  ROUND(SUM(oi.line_amount), 2) AS total_sales_inr
FROM Order_Items oi
JOIN Products p ON oi.product_id = p.product_id
GROUP BY p.product_id, p.product_name, p.category, p.brand
ORDER BY total_sales_inr DESC, total_units_sold DESC
LIMIT 10;

-- QUERY 08: Top 10 customers by purchase value (excluding NULL customer_id)
SELECT
  c.customer_id,
  c.customer_name,
  COALESCE(c.city, 'Unknown') AS city,
  COUNT(DISTINCT o.order_id) AS total_orders,
  ROUND(COALESCE(SUM(oi.line_amount), 0), 2) AS total_purchase_value_inr
FROM Customers c
JOIN Orders o ON c.customer_id = o.customer_id
LEFT JOIN Order_Items oi ON o.order_id = oi.order_id
GROUP BY c.customer_id, c.customer_name, COALESCE(c.city, 'Unknown')
ORDER BY total_purchase_value_inr DESC, total_orders DESC
LIMIT 10;

-- QUERY 09: City-wise sales
WITH order_items_agg AS (
  SELECT order_id, SUM(line_amount) AS gross_order_value
  FROM Order_Items
  GROUP BY order_id
),
order_payments_agg AS (
  SELECT
    order_id,
    SUM(CASE WHEN payment_status = 'successful' THEN COALESCE(payment_amount, 0) ELSE 0 END) AS successful_paid,
    SUM(CASE WHEN payment_status = 'refunded' THEN COALESCE(payment_amount, 0) ELSE 0 END) AS refunded_amount
  FROM Payments
  WHERE order_id IS NOT NULL
  GROUP BY order_id
)
SELECT
  COALESCE(c.city, 'Unknown') AS city,
  COUNT(DISTINCT o.order_id) AS total_orders,
  COUNT(DISTINCT o.customer_id) AS unique_customers,
  ROUND(SUM(COALESCE(oi.gross_order_value, 0)), 2) AS gross_order_value_inr,
  ROUND(SUM(COALESCE(op.successful_paid, 0) - COALESCE(op.refunded_amount, 0)), 2) AS net_paid_revenue_inr
FROM Orders o
LEFT JOIN Customers c ON o.customer_id = c.customer_id
LEFT JOIN order_items_agg oi ON o.order_id = oi.order_id
LEFT JOIN order_payments_agg op ON o.order_id = op.order_id
GROUP BY COALESCE(c.city, 'Unknown')
ORDER BY gross_order_value_inr DESC;

-- QUERY 10: Repeat customers (> 1 distinct order, excluding NULL customer_id)
SELECT
  c.customer_id,
  c.customer_name,
  COALESCE(c.city, 'Unknown') AS city,
  COUNT(DISTINCT o.order_id) AS order_count,
  ROUND(COALESCE(SUM(o.total_amount), 0), 2) AS total_order_value_inr
FROM Customers c
JOIN Orders o ON c.customer_id = o.customer_id
GROUP BY c.customer_id, c.customer_name, COALESCE(c.city, 'Unknown')
HAVING COUNT(DISTINCT o.order_id) > 1
ORDER BY order_count DESC, total_order_value_inr DESC;

-- QUERY 11: Failed payments
SELECT
  payment_id,
  order_id,
  order_reference_raw,
  payment_date,
  payment_method,
  payment_amount,
  payment_status
FROM Payments
WHERE payment_status = 'failed'
ORDER BY payment_date, payment_id;

-- QUERY 12: Cancelled orders
SELECT
  order_id,
  source_system,
  source_order_id,
  customer_id,
  order_date,
  total_amount,
  order_status
FROM Orders
WHERE order_status = 'cancelled'
ORDER BY order_date, order_id;

-- QUERY 13: Pending deliveries (open/in-flight deliveries)
SELECT
  delivery_id,
  order_id,
  order_reference_raw,
  courier_partner,
  dispatch_date,
  delivery_date,
  delivery_status
FROM Deliveries
WHERE delivery_status IN ('pending', 'dispatched', 'in_transit')
ORDER BY dispatch_date, delivery_id;

-- QUERY 14: Delivered versus returned orders
SELECT
  'Orders.order_status' AS source_dimension,
  order_status AS status_label,
  COUNT(DISTINCT order_id) AS order_count
FROM Orders
WHERE order_status IN ('delivered', 'returned')
GROUP BY order_status
UNION ALL
SELECT
  'Deliveries.delivery_status' AS source_dimension,
  delivery_status AS status_label,
  COUNT(DISTINCT delivery_id) AS order_count
FROM Deliveries
WHERE delivery_status IN ('delivered', 'returned')
GROUP BY delivery_status;

-- QUERY 15: Payment and order amount differences (ABS difference > INR 0.01)
WITH paid_summary AS (
  SELECT
    order_id,
    ROUND(SUM(CASE WHEN payment_status = 'successful' THEN payment_amount ELSE 0 END), 2) AS successful_paid_inr
  FROM Payments
  WHERE order_id IS NOT NULL AND payment_status = 'successful' AND payment_amount IS NOT NULL
  GROUP BY order_id
)
SELECT
  o.order_id,
  o.source_system,
  o.order_status,
  o.total_amount AS order_amount_inr,
  p.successful_paid_inr,
  ROUND(o.total_amount - p.successful_paid_inr, 2) AS difference_inr
FROM Orders o
JOIN paid_summary p ON o.order_id = p.order_id
WHERE o.total_amount IS NOT NULL
  AND ABS(o.total_amount - p.successful_paid_inr) > 0.01
ORDER BY ABS(o.total_amount - p.successful_paid_inr) DESC;

-- QUERY 16: Low-stock products (threshold stock_quantity <= 5 or unknown stock) joined with sales
SELECT
  p.product_id,
  p.product_name,
  p.category,
  p.brand,
  p.stock_quantity,
  COALESCE(SUM(oi.quantity), 0) AS total_units_sold,
  ROUND(COALESCE(SUM(oi.line_amount), 0), 2) AS total_sales_inr
FROM Products p
LEFT JOIN Order_Items oi ON p.product_id = oi.product_id
WHERE p.stock_quantity IS NULL OR p.stock_quantity <= 5
GROUP BY p.product_id, p.product_name, p.category, p.brand, p.stock_quantity
ORDER BY p.stock_quantity IS NULL DESC, p.stock_quantity ASC, total_sales_inr DESC;
