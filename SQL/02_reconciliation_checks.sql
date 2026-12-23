USE ShopSphere_Ecommerce_DB;





-- Assumptions:
-- 1. Payments.payment_status = 'successful' means payment received.
-- 2. Orders.order_amount is the expected amount for an order.
-- 3. Payments.order_id and Deliveries.order_id contain the
--    normalized ShopSphere order_id where available.
-- 4. Amount comparison uses the SUM of successful payments per order.
-- ============================================================


-- RECONCILIATION QUERY 1:
-- Orders Without Any Payment Record
-- Finds orders that have no matching row in Payments.

SELECT
    o.order_id,
    o.customer_id,
    o.order_date,
    o.order_amount,
    o.order_status
FROM Orders AS o
WHERE NOT EXISTS (
    SELECT 1
    FROM Payments AS p
    WHERE p.order_id = o.order_id
)
ORDER BY o.order_id;


-- RECONCILIATION QUERY 2:
-- Payments Without Matching Orders
-- Includes payment rows whose order_id is NULL or does not
-- match an order in the Orders table.

SELECT
    p.payment_id,
    p.order_id,
    p.order_reference_raw,
    p.payment_date,
    p.payment_amount,
    p.payment_status
FROM Payments AS p
LEFT JOIN Orders AS o
    ON p.order_id = o.order_id
WHERE o.order_id IS NULL
ORDER BY p.payment_id;


-- RECONCILIATION QUERY 3:
-- Successful Payment Amount Mismatches
-- Compares each order amount with the total successful payments.
-- GROUP BY in the subquery prevents duplicate order rows when
-- an order has multiple payment records.

SELECT
    o.order_id,
    o.customer_id,
    o.order_amount AS expected_order_amount,
    COALESCE(p.successful_payment_amount, 0) AS successful_payment_amount,
    o.order_amount - COALESCE(p.successful_payment_amount, 0)
        AS amount_difference
FROM Orders AS o
LEFT JOIN (
    SELECT
        order_id,
        SUM(payment_amount) AS successful_payment_amount
    FROM Payments
    WHERE LOWER(payment_status) = 'successful'
      AND order_id IS NOT NULL
    GROUP BY order_id
) AS p
    ON o.order_id = p.order_id
WHERE ABS(
    o.order_amount - COALESCE(p.successful_payment_amount, 0)
) > 0.01
ORDER BY ABS(
    o.order_amount - COALESCE(p.successful_payment_amount, 0)
) DESC;


-- RECONCILIATION QUERY 4:
-- Cancelled Orders With Successful Payments
-- These orders may need a refund or further investigation.

SELECT
    o.order_id,
    o.customer_id,
    o.order_date,
    o.order_amount,
    o.order_status,
    p.payment_id,
    p.payment_amount,
    p.payment_status,
    p.payment_date
FROM Orders AS o
JOIN Payments AS p
    ON o.order_id = p.order_id
WHERE LOWER(o.order_status) = 'cancelled'
  AND LOWER(p.payment_status) = 'successful'
ORDER BY o.order_id, p.payment_id;


-- RECONCILIATION QUERY 5:
-- Paid Orders Missing Delivery Records
-- "Paid" means at least one successful payment exists.
-- Checks for the absence of any matching delivery record.

SELECT
    o.order_id,
    o.customer_id,
    o.order_date,
    o.order_amount,
    o.order_status
FROM Orders AS o
WHERE EXISTS (
    SELECT 1
    FROM Payments AS p
    WHERE p.order_id = o.order_id
      AND LOWER(p.payment_status) = 'successful'
)
AND NOT EXISTS (
    SELECT 1
    FROM Deliveries AS d
    WHERE d.order_id = o.order_id
)
ORDER BY o.order_id;


-- RECONCILIATION QUERY 6:
-- Deliveries Marked Delivered When the Order Is Cancelled
-- These records indicate a possible order/delivery status conflict.

SELECT
    o.order_id,
    o.customer_id,
    o.order_status,
    d.delivery_id,
    d.delivery_status,
    d.courier_partner,
    d.dispatch_date,
    d.delivery_date
FROM Orders AS o
JOIN Deliveries AS d
    ON o.order_id = d.order_id
WHERE LOWER(o.order_status) = 'cancelled'
  AND LOWER(d.delivery_status) = 'delivered'
ORDER BY o.order_id, d.delivery_id;


