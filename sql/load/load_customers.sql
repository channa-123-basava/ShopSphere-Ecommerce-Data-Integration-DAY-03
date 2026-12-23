-- Idempotent staging-to-target upsert for Customers (MySQL 8.0)
USE ShopSphere_Ecommerce_DB;

INSERT INTO ShopSphere_Ecommerce_DB.Customers (
  customer_id, customer_name, email, mobile_number, city, registration_date, record_hash
)
SELECT
  s.customer_id, s.customer_name, s.email, s.mobile_number, s.city, s.registration_date, s.record_hash
FROM ShopSphere_Staging.stg_customers AS s
WHERE s.batch_id = @batch_id
ON DUPLICATE KEY UPDATE
  customer_name     = IF(Customers.record_hash <> s.record_hash, s.customer_name, Customers.customer_name),
  email             = IF(Customers.record_hash <> s.record_hash, s.email, Customers.email),
  mobile_number     = IF(Customers.record_hash <> s.record_hash, s.mobile_number, Customers.mobile_number),
  city              = IF(Customers.record_hash <> s.record_hash, s.city, Customers.city),
  registration_date = IF(Customers.record_hash <> s.record_hash, s.registration_date, Customers.registration_date),
  record_hash       = IF(Customers.record_hash <> s.record_hash, s.record_hash, Customers.record_hash);
