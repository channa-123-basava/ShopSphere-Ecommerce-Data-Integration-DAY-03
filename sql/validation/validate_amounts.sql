-- Validate order line amounts, order header totals, and preserved payment mismatches
USE ShopSphere_Ecommerce_DB;

-- 1. Check Order_Items line_amount == quantity * unit_price
SELECT 'line_amount_formula_mismatch' AS check_name, COUNT(*) AS count_val
FROM Order_Items
WHERE quantity IS NOT NULL
  AND unit_price IS NOT NULL
  AND (line_amount IS NULL OR ABS(line_amount - ROUND(quantity * unit_price, 2)) > 0.01)
UNION ALL
-- 2. Check Orders.total_amount matches SUM(Order_Items.line_amount)
SELECT 'order_total_vs_items_mismatch', COUNT(*)
FROM Orders o
LEFT JOIN (
  SELECT order_id,
         CASE WHEN SUM(CASE WHEN line_amount IS NULL THEN 1 ELSE 0 END) > 0 THEN NULL
              ELSE SUM(line_amount) END AS items_total
  FROM Order_Items
  GROUP BY order_id
) oi ON o.order_id = oi.order_id
WHERE (o.total_amount IS NULL AND oi.items_total IS NOT NULL)
   OR (o.total_amount IS NOT NULL AND oi.items_total IS NULL)
   OR (o.total_amount IS NOT NULL AND oi.items_total IS NOT NULL AND ABS(o.total_amount - oi.items_total) > 0.01)
UNION ALL
-- 3. Confirm payment mismatches (> INR 0.01) are preserved and identifiable
SELECT 'preserved_payment_mismatches', COUNT(*)
FROM Orders o
JOIN (
  SELECT order_id, SUM(payment_amount) AS paid_sum
  FROM Payments
  WHERE order_id IS NOT NULL AND payment_status = 'successful' AND payment_amount IS NOT NULL
  GROUP BY order_id
) p ON o.order_id = p.order_id
WHERE o.total_amount IS NOT NULL AND ABS(o.total_amount - p.paid_sum) > 0.01;
