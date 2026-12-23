-- Validate row counts across all six core tables in ShopSphere_Ecommerce_DB
USE ShopSphere_Ecommerce_DB;

SELECT 'Customers' AS table_name, COUNT(*) AS row_count FROM Customers
UNION ALL
SELECT 'Products', COUNT(*) FROM Products
UNION ALL
SELECT 'Orders', COUNT(*) FROM Orders
UNION ALL
SELECT 'Order_Items', COUNT(*) FROM Order_Items
UNION ALL
SELECT 'Payments', COUNT(*) FROM Payments
UNION ALL
SELECT 'Deliveries', COUNT(*) FROM Deliveries;
