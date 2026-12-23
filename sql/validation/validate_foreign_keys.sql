-- Validate foreign key integrity across all child-parent relationships
USE ShopSphere_Ecommerce_DB;

SELECT 'orders_missing_customer_master' AS check_name, COUNT(*) AS violation_count
FROM Orders o
LEFT JOIN Customers c ON o.customer_id = c.customer_id
WHERE o.customer_id IS NOT NULL AND c.customer_id IS NULL
UNION ALL
SELECT 'order_items_missing_order', COUNT(*)
FROM Order_Items oi
LEFT JOIN Orders o ON oi.order_id = o.order_id
WHERE o.order_id IS NULL
UNION ALL
SELECT 'order_items_missing_product_master', COUNT(*)
FROM Order_Items oi
LEFT JOIN Products p ON oi.product_id = p.product_id
WHERE oi.product_id IS NOT NULL AND p.product_id IS NULL
UNION ALL
SELECT 'payments_missing_order_master', COUNT(*)
FROM Payments pay
LEFT JOIN Orders o ON pay.order_id = o.order_id
WHERE pay.order_id IS NOT NULL AND o.order_id IS NULL
UNION ALL
SELECT 'deliveries_missing_order_master', COUNT(*)
FROM Deliveries d
LEFT JOIN Orders o ON d.order_id = o.order_id
WHERE d.order_id IS NOT NULL AND o.order_id IS NULL;
