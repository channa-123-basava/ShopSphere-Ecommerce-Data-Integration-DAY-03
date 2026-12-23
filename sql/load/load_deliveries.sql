-- Idempotent staging-to-target upsert for Deliveries (MySQL 8.0)
USE ShopSphere_Ecommerce_DB;

INSERT INTO ShopSphere_Ecommerce_DB.Deliveries (
  delivery_id, order_id, order_reference_raw, courier_partner, dispatch_date, delivery_date, delivery_status, record_hash
)
SELECT
  s.delivery_id, s.order_id, s.order_reference_raw, s.courier_partner, s.dispatch_date, s.delivery_date, s.delivery_status, s.record_hash
FROM ShopSphere_Staging.stg_deliveries AS s
WHERE s.batch_id = @batch_id
ON DUPLICATE KEY UPDATE
  order_id            = IF(Deliveries.record_hash <> s.record_hash, s.order_id, Deliveries.order_id),
  order_reference_raw = IF(Deliveries.record_hash <> s.record_hash, s.order_reference_raw, Deliveries.order_reference_raw),
  courier_partner     = IF(Deliveries.record_hash <> s.record_hash, s.courier_partner, Deliveries.courier_partner),
  dispatch_date       = IF(Deliveries.record_hash <> s.record_hash, s.dispatch_date, Deliveries.dispatch_date),
  delivery_date       = IF(Deliveries.record_hash <> s.record_hash, s.delivery_date, Deliveries.delivery_date),
  delivery_status     = IF(Deliveries.record_hash <> s.record_hash, s.delivery_status, Deliveries.delivery_status),
  record_hash         = IF(Deliveries.record_hash <> s.record_hash, s.record_hash, Deliveries.record_hash);
