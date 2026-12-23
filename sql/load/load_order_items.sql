-- Idempotent staging-to-target upsert for Order_Items (MySQL 8.0)
USE ShopSphere_Ecommerce_DB;

INSERT INTO ShopSphere_Ecommerce_DB.Order_Items (
  order_item_id, order_id, product_id, quantity, unit_price, line_amount, record_hash
)
SELECT
  s.order_item_id, s.order_id, s.product_id, s.quantity, s.unit_price, s.line_amount, s.record_hash
FROM ShopSphere_Staging.stg_order_items AS s
WHERE s.batch_id = @batch_id
ON DUPLICATE KEY UPDATE
  order_id    = IF(Order_Items.record_hash <> s.record_hash, s.order_id, Order_Items.order_id),
  product_id  = IF(Order_Items.record_hash <> s.record_hash, s.product_id, Order_Items.product_id),
  quantity    = IF(Order_Items.record_hash <> s.record_hash, s.quantity, Order_Items.quantity),
  unit_price  = IF(Order_Items.record_hash <> s.record_hash, s.unit_price, Order_Items.unit_price),
  line_amount = IF(Order_Items.record_hash <> s.record_hash, s.line_amount, Order_Items.line_amount),
  record_hash = IF(Order_Items.record_hash <> s.record_hash, s.record_hash, Order_Items.record_hash);
