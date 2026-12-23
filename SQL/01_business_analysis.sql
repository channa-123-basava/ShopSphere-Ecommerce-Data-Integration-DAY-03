USE ShopSphere_Ecommerce_DB;

-- QUERY 1: Website vs Mobile Orders
SELECT
    source_system,
    COUNT(*) AS total_orders
FROM Orders
GROUP BY source_system;


-- QUERY 2: Total Order Revenue (excluding cancelled and returned)
SELECT
    SUM(order_amount) AS total_revenue
FROM Orders
WHERE LOWER(order_status) NOT IN ('cancelled', 'returned');


-- QUERY 3: Order Status Summary
SELECT
    order_status,
    COUNT(*) AS total_orders
FROM Orders
GROUP BY order_status
ORDER BY total_orders DESC;


-- QUERY 4: Category-wise Sales
SELECT
    p.category,
    SUM(oi.quantity) AS total_quantity_sold,
    SUM(oi.line_amount) AS total_sales
FROM Order_Items AS oi
JOIN Products AS p
    ON oi.product_id = p.product_id
JOIN Orders AS o
    ON oi.order_id = o.order_id
WHERE LOWER(o.order_status) NOT IN ('cancelled', 'returned')
GROUP BY p.category
ORDER BY total_sales DESC;


-- QUERY 5: Top 10 Best-Selling Products
SELECT
    p.product_id,
    p.product_name,
    p.category,
    SUM(oi.quantity) AS total_quantity_sold,
    SUM(oi.line_amount) AS total_sales
FROM Order_Items AS oi
JOIN Products AS p
    ON oi.product_id = p.product_id
JOIN Orders AS o
    ON oi.order_id = o.order_id
WHERE LOWER(o.order_status) NOT IN ('cancelled', 'returned')
GROUP BY
    p.product_id,
    p.product_name,
    p.category
ORDER BY total_quantity_sold DESC
LIMIT 10;


-- QUERY 6: Top 10 Customers by Purchase Value
SELECT
    c.customer_id,
    c.customer_name,
    c.city,
    COUNT(o.order_id) AS total_orders,
    SUM(o.order_amount) AS total_purchase_value
FROM Customers AS c
JOIN Orders AS o
    ON c.customer_id = o.customer_id
WHERE LOWER(o.order_status) NOT IN ('cancelled', 'returned')
GROUP BY
    c.customer_id,
    c.customer_name,
    c.city
ORDER BY total_purchase_value DESC
LIMIT 10;

-- QUERY 7: Daily Revenue

SELECT
    STR_TO_DATE(order_date, '%Y-%m-%d') AS sales_date,
    COUNT(*) AS total_orders,
    SUM(order_amount) AS daily_revenue
FROM Orders
WHERE LOWER(order_status) NOT IN ('cancelled', 'returned')
GROUP BY STR_TO_DATE(order_date, '%Y-%m-%d')
ORDER BY sales_date;

-- QUERY 8: Monthly Revenue

SELECT
    DATE_FORMAT(
        STR_TO_DATE(order_date, '%Y-%m-%d'),
        '%Y-%m'
    ) AS sales_month,
    COUNT(*) AS total_orders,
    SUM(order_amount) AS monthly_revenue
FROM Orders
WHERE LOWER(order_status) NOT IN ('cancelled', 'returned')
GROUP BY sales_month
ORDER BY sales_month;

-- QUERY 9: Payment Method Summary
SELECT
    payment_method,
    COUNT(*) AS total_transactions,
    SUM(payment_amount) AS total_payment_amount,
    SUM(CASE WHEN LOWER(payment_status) = 'successful' THEN 1 ELSE 0 END)
        AS successful_payments,
    SUM(CASE WHEN LOWER(payment_status) = 'failed' THEN 1 ELSE 0 END)
        AS failed_payments,
    SUM(CASE WHEN LOWER(payment_status) = 'pending' THEN 1 ELSE 0 END)
        AS pending_payments
FROM Payments
GROUP BY payment_method
ORDER BY total_transactions DESC;


-- QUERY 10: Find All Cancelled Orders
SELECT
    order_id,
    customer_id,
    order_date,
    order_amount,
    order_status
FROM Orders
WHERE LOWER(order_status) = 'cancelled'
ORDER BY order_date;


-- QUERY 11: Orders with Pending or Missing Deliveries
-- Includes non-terminal orders that have no delivery record or are not delivered.
SELECT
    o.order_id,
    o.customer_id,
    o.order_status,
    d.delivery_id,
    d.delivery_status
FROM Orders AS o
LEFT JOIN Deliveries AS d
    ON o.order_id = d.order_id
WHERE LOWER(o.order_status) NOT IN ('cancelled', 'returned', 'delivered')
  AND (
      d.delivery_id IS NULL
      OR LOWER(d.delivery_status) NOT IN ('delivered', 'returned')
  )
ORDER BY o.order_id;


-- QUERY 12: Delivered vs Returned Orders
SELECT
    order_status,
    COUNT(*) AS total_orders,
    SUM(order_amount) AS total_order_amount
FROM Orders
WHERE LOWER(order_status) IN ('delivered', 'returned')
GROUP BY order_status;


-- QUERY 13: City-wise Customer and Sales Summary
SELECT
    c.city,
    COUNT(DISTINCT c.customer_id) AS total_customers,
    COUNT(
        CASE
            WHEN LOWER(o.order_status) NOT IN ('cancelled', 'returned')
            THEN o.order_id
        END
    ) AS total_valid_orders,
    COALESCE(
        SUM(
            CASE
                WHEN LOWER(o.order_status) NOT IN ('cancelled', 'returned')
                THEN o.order_amount
                ELSE 0
            END
        ),
        0
    ) AS total_sales
FROM Customers AS c
LEFT JOIN Orders AS o
    ON c.customer_id = o.customer_id
GROUP BY c.city
ORDER BY total_sales DESC;


-- QUERY 14: Low-Stock but High-Selling Products
-- Low-stock threshold is set to 10 units; adjust if your team uses another threshold.
SELECT
    p.product_id,
    p.product_name,
    p.category,
    p.stock_quantity,
    SUM(oi.quantity) AS total_quantity_sold,
    SUM(oi.line_amount) AS total_sales
FROM Products AS p
JOIN Order_Items AS oi
    ON p.product_id = oi.product_id
JOIN Orders AS o
    ON oi.order_id = o.order_id
WHERE LOWER(o.order_status) NOT IN ('cancelled', 'returned')
  AND p.stock_quantity <= 10
GROUP BY
    p.product_id,
    p.product_name,
    p.category,
    p.stock_quantity
ORDER BY total_quantity_sold DESC;


-- QUERY 15: Repeat Customers (at least 2 valid orders)
SELECT
    c.customer_id,
    c.customer_name,
    c.city,
    COUNT(o.order_id) AS total_orders,
    SUM(o.order_amount) AS total_purchase_value
FROM Customers AS c
JOIN Orders AS o
    ON c.customer_id = o.customer_id
WHERE LOWER(o.order_status) NOT IN ('cancelled', 'returned')
GROUP BY
    c.customer_id,
    c.customer_name,
    c.city
HAVING COUNT(o.order_id) >= 2
ORDER BY total_orders DESC, total_purchase_value DESC;
