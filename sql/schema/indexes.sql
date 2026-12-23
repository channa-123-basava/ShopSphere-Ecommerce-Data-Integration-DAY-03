-- Idempotent secondary indexes for ShopSphere_Ecommerce_DB (MySQL 8.0)

USE ShopSphere_Ecommerce_DB;

-- Customers indexes
SET @s = IF((SELECT COUNT(*) FROM INFORMATION_SCHEMA.STATISTICS WHERE TABLE_SCHEMA='ShopSphere_Ecommerce_DB' AND TABLE_NAME='Customers' AND INDEX_NAME='idx_customers_city') = 0,
  'CREATE INDEX idx_customers_city ON Customers(city)', 'SELECT 1');
PREPARE stmt FROM @s; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @s = IF((SELECT COUNT(*) FROM INFORMATION_SCHEMA.STATISTICS WHERE TABLE_SCHEMA='ShopSphere_Ecommerce_DB' AND TABLE_NAME='Customers' AND INDEX_NAME='idx_customers_mobile') = 0,
  'CREATE INDEX idx_customers_mobile ON Customers(mobile_number)', 'SELECT 1');
PREPARE stmt FROM @s; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @s = IF((SELECT COUNT(*) FROM INFORMATION_SCHEMA.STATISTICS WHERE TABLE_SCHEMA='ShopSphere_Ecommerce_DB' AND TABLE_NAME='Customers' AND INDEX_NAME='idx_customers_email') = 0,
  'CREATE INDEX idx_customers_email ON Customers(email)', 'SELECT 1');
PREPARE stmt FROM @s; EXECUTE stmt; DEALLOCATE PREPARE stmt;

-- Products indexes
SET @s = IF((SELECT COUNT(*) FROM INFORMATION_SCHEMA.STATISTICS WHERE TABLE_SCHEMA='ShopSphere_Ecommerce_DB' AND TABLE_NAME='Products' AND INDEX_NAME='idx_products_category') = 0,
  'CREATE INDEX idx_products_category ON Products(category)', 'SELECT 1');
PREPARE stmt FROM @s; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @s = IF((SELECT COUNT(*) FROM INFORMATION_SCHEMA.STATISTICS WHERE TABLE_SCHEMA='ShopSphere_Ecommerce_DB' AND TABLE_NAME='Products' AND INDEX_NAME='idx_products_brand') = 0,
  'CREATE INDEX idx_products_brand ON Products(brand)', 'SELECT 1');
PREPARE stmt FROM @s; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @s = IF((SELECT COUNT(*) FROM INFORMATION_SCHEMA.STATISTICS WHERE TABLE_SCHEMA='ShopSphere_Ecommerce_DB' AND TABLE_NAME='Products' AND INDEX_NAME='idx_products_stock') = 0,
  'CREATE INDEX idx_products_stock ON Products(stock_quantity)', 'SELECT 1');
PREPARE stmt FROM @s; EXECUTE stmt; DEALLOCATE PREPARE stmt;

-- Orders indexes
SET @s = IF((SELECT COUNT(*) FROM INFORMATION_SCHEMA.STATISTICS WHERE TABLE_SCHEMA='ShopSphere_Ecommerce_DB' AND TABLE_NAME='Orders' AND INDEX_NAME='idx_orders_customer') = 0,
  'CREATE INDEX idx_orders_customer ON Orders(customer_id)', 'SELECT 1');
PREPARE stmt FROM @s; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @s = IF((SELECT COUNT(*) FROM INFORMATION_SCHEMA.STATISTICS WHERE TABLE_SCHEMA='ShopSphere_Ecommerce_DB' AND TABLE_NAME='Orders' AND INDEX_NAME='idx_orders_date') = 0,
  'CREATE INDEX idx_orders_date ON Orders(order_date)', 'SELECT 1');
PREPARE stmt FROM @s; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @s = IF((SELECT COUNT(*) FROM INFORMATION_SCHEMA.STATISTICS WHERE TABLE_SCHEMA='ShopSphere_Ecommerce_DB' AND TABLE_NAME='Orders' AND INDEX_NAME='idx_orders_status') = 0,
  'CREATE INDEX idx_orders_status ON Orders(order_status)', 'SELECT 1');
PREPARE stmt FROM @s; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @s = IF((SELECT COUNT(*) FROM INFORMATION_SCHEMA.STATISTICS WHERE TABLE_SCHEMA='ShopSphere_Ecommerce_DB' AND TABLE_NAME='Orders' AND INDEX_NAME='idx_orders_source_date') = 0,
  'CREATE INDEX idx_orders_source_date ON Orders(source_system, order_date)', 'SELECT 1');
PREPARE stmt FROM @s; EXECUTE stmt; DEALLOCATE PREPARE stmt;

-- Order_Items indexes
SET @s = IF((SELECT COUNT(*) FROM INFORMATION_SCHEMA.STATISTICS WHERE TABLE_SCHEMA='ShopSphere_Ecommerce_DB' AND TABLE_NAME='Order_Items' AND INDEX_NAME='idx_items_order') = 0,
  'CREATE INDEX idx_items_order ON Order_Items(order_id)', 'SELECT 1');
PREPARE stmt FROM @s; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @s = IF((SELECT COUNT(*) FROM INFORMATION_SCHEMA.STATISTICS WHERE TABLE_SCHEMA='ShopSphere_Ecommerce_DB' AND TABLE_NAME='Order_Items' AND INDEX_NAME='idx_items_product') = 0,
  'CREATE INDEX idx_items_product ON Order_Items(product_id)', 'SELECT 1');
PREPARE stmt FROM @s; EXECUTE stmt; DEALLOCATE PREPARE stmt;

-- Payments indexes
SET @s = IF((SELECT COUNT(*) FROM INFORMATION_SCHEMA.STATISTICS WHERE TABLE_SCHEMA='ShopSphere_Ecommerce_DB' AND TABLE_NAME='Payments' AND INDEX_NAME='idx_payments_order') = 0,
  'CREATE INDEX idx_payments_order ON Payments(order_id)', 'SELECT 1');
PREPARE stmt FROM @s; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @s = IF((SELECT COUNT(*) FROM INFORMATION_SCHEMA.STATISTICS WHERE TABLE_SCHEMA='ShopSphere_Ecommerce_DB' AND TABLE_NAME='Payments' AND INDEX_NAME='idx_payments_status') = 0,
  'CREATE INDEX idx_payments_status ON Payments(payment_status)', 'SELECT 1');
PREPARE stmt FROM @s; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @s = IF((SELECT COUNT(*) FROM INFORMATION_SCHEMA.STATISTICS WHERE TABLE_SCHEMA='ShopSphere_Ecommerce_DB' AND TABLE_NAME='Payments' AND INDEX_NAME='idx_payments_date') = 0,
  'CREATE INDEX idx_payments_date ON Payments(payment_date)', 'SELECT 1');
PREPARE stmt FROM @s; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @s = IF((SELECT COUNT(*) FROM INFORMATION_SCHEMA.STATISTICS WHERE TABLE_SCHEMA='ShopSphere_Ecommerce_DB' AND TABLE_NAME='Payments' AND INDEX_NAME='idx_payments_order_ref_raw') = 0,
  'CREATE INDEX idx_payments_order_ref_raw ON Payments(order_reference_raw)', 'SELECT 1');
PREPARE stmt FROM @s; EXECUTE stmt; DEALLOCATE PREPARE stmt;

-- Deliveries indexes
SET @s = IF((SELECT COUNT(*) FROM INFORMATION_SCHEMA.STATISTICS WHERE TABLE_SCHEMA='ShopSphere_Ecommerce_DB' AND TABLE_NAME='Deliveries' AND INDEX_NAME='idx_deliveries_order') = 0,
  'CREATE INDEX idx_deliveries_order ON Deliveries(order_id)', 'SELECT 1');
PREPARE stmt FROM @s; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @s = IF((SELECT COUNT(*) FROM INFORMATION_SCHEMA.STATISTICS WHERE TABLE_SCHEMA='ShopSphere_Ecommerce_DB' AND TABLE_NAME='Deliveries' AND INDEX_NAME='idx_deliveries_status') = 0,
  'CREATE INDEX idx_deliveries_status ON Deliveries(delivery_status)', 'SELECT 1');
PREPARE stmt FROM @s; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @s = IF((SELECT COUNT(*) FROM INFORMATION_SCHEMA.STATISTICS WHERE TABLE_SCHEMA='ShopSphere_Ecommerce_DB' AND TABLE_NAME='Deliveries' AND INDEX_NAME='idx_deliveries_courier') = 0,
  'CREATE INDEX idx_deliveries_courier ON Deliveries(courier_partner)', 'SELECT 1');
PREPARE stmt FROM @s; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @s = IF((SELECT COUNT(*) FROM INFORMATION_SCHEMA.STATISTICS WHERE TABLE_SCHEMA='ShopSphere_Ecommerce_DB' AND TABLE_NAME='Deliveries' AND INDEX_NAME='idx_deliveries_order_ref_raw') = 0,
  'CREATE INDEX idx_deliveries_order_ref_raw ON Deliveries(order_reference_raw)', 'SELECT 1');
PREPARE stmt FROM @s; EXECUTE stmt; DEALLOCATE PREPARE stmt;
