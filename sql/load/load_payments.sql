-- Idempotent staging-to-target upsert for Payments (MySQL 8.0)
USE ShopSphere_Ecommerce_DB;

INSERT INTO ShopSphere_Ecommerce_DB.Payments (
  payment_id, order_id, order_reference_raw, payment_date, payment_method, payment_amount, payment_status, record_hash
)
SELECT
  s.payment_id, s.order_id, s.order_reference_raw, s.payment_date, s.payment_method, s.payment_amount, s.payment_status, s.record_hash
FROM ShopSphere_Staging.stg_payments AS s
WHERE s.batch_id = @batch_id
ON DUPLICATE KEY UPDATE
  order_id            = IF(Payments.record_hash <> s.record_hash, s.order_id, Payments.order_id),
  order_reference_raw = IF(Payments.record_hash <> s.record_hash, s.order_reference_raw, Payments.order_reference_raw),
  payment_date        = IF(Payments.record_hash <> s.record_hash, s.payment_date, Payments.payment_date),
  payment_method      = IF(Payments.record_hash <> s.record_hash, s.payment_method, Payments.payment_method),
  payment_amount      = IF(Payments.record_hash <> s.record_hash, s.payment_amount, Payments.payment_amount),
  payment_status      = IF(Payments.record_hash <> s.record_hash, s.payment_status, Payments.payment_status),
  record_hash         = IF(Payments.record_hash <> s.record_hash, s.record_hash, Payments.record_hash);
