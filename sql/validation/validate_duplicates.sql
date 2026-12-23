-- Validate absence of unintended duplicate business keys across all six tables
USE ShopSphere_Ecommerce_DB;

SELECT 'Customers.customer_id' AS key_check, COUNT(*) AS duplicate_key_groups
FROM (SELECT customer_id FROM Customers GROUP BY customer_id HAVING COUNT(*) > 1) t
UNION ALL
SELECT 'Products.product_id', COUNT(*)
FROM (SELECT product_id FROM Products GROUP BY product_id HAVING COUNT(*) > 1) t
UNION ALL
SELECT 'Orders.order_id', COUNT(*)
FROM (SELECT order_id FROM Orders GROUP BY order_id HAVING COUNT(*) > 1) t
UNION ALL
SELECT 'Orders.(source_system,source_order_id)', COUNT(*)
FROM (SELECT source_system, source_order_id FROM Orders GROUP BY source_system, source_order_id HAVING COUNT(*) > 1) t
UNION ALL
SELECT 'Order_Items.order_item_id', COUNT(*)
FROM (SELECT order_item_id FROM Order_Items GROUP BY order_item_id HAVING COUNT(*) > 1) t
UNION ALL
SELECT 'Payments.payment_id', COUNT(*)
FROM (SELECT payment_id FROM Payments GROUP BY payment_id HAVING COUNT(*) > 1) t
UNION ALL
SELECT 'Deliveries.delivery_id', COUNT(*)
FROM (SELECT delivery_id FROM Deliveries GROUP BY delivery_id HAVING COUNT(*) > 1) t;
