-- Idempotent staging-to-target upsert for Products (MySQL 8.0)
USE ShopSphere_Ecommerce_DB;

INSERT INTO ShopSphere_Ecommerce_DB.Products (
  product_id, product_name, category, brand, unit_price, stock_quantity, record_hash
)
SELECT
  s.product_id, s.product_name, s.category, s.brand, s.unit_price, s.stock_quantity, s.record_hash
FROM ShopSphere_Staging.stg_products AS s
WHERE s.batch_id = @batch_id
ON DUPLICATE KEY UPDATE
  product_name   = IF(Products.record_hash <> s.record_hash, s.product_name, Products.product_name),
  category       = IF(Products.record_hash <> s.record_hash, s.category, Products.category),
  brand          = IF(Products.record_hash <> s.record_hash, s.brand, Products.brand),
  unit_price     = IF(Products.record_hash <> s.record_hash, s.unit_price, Products.unit_price),
  stock_quantity = IF(Products.record_hash <> s.record_hash, s.stock_quantity, Products.stock_quantity),
  record_hash    = IF(Products.record_hash <> s.record_hash, s.record_hash, Products.record_hash);
