-- Idempotent staging-to-target upsert for Orders (MySQL 8.0)
USE ShopSphere_Ecommerce_DB;

INSERT INTO ShopSphere_Ecommerce_DB.Orders (
  order_id, source_order_id, customer_id, source_system, order_date, order_status, total_amount, record_hash
)
SELECT
  s.order_id, s.source_order_id, s.customer_id, s.source_system, s.order_date, s.order_status, s.total_amount, s.record_hash
FROM ShopSphere_Staging.stg_orders AS s
WHERE s.batch_id = @batch_id
ON DUPLICATE KEY UPDATE
  source_order_id = IF(Orders.record_hash <> s.record_hash, s.source_order_id, Orders.source_order_id),
  customer_id     = IF(Orders.record_hash <> s.record_hash, s.customer_id, Orders.customer_id),
  source_system   = IF(Orders.record_hash <> s.record_hash, s.source_system, Orders.source_system),
  order_date      = IF(Orders.record_hash <> s.record_hash, s.order_date, Orders.order_date),
  order_status    = IF(Orders.record_hash <> s.record_hash, s.order_status, Orders.order_status),
  total_amount    = IF(Orders.record_hash <> s.record_hash, s.total_amount, Orders.total_amount),
  record_hash     = IF(Orders.record_hash <> s.record_hash, s.record_hash, Orders.record_hash);
