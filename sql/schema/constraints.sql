-- Idempotent UNIQUE, FOREIGN KEY, and CHECK constraints for ShopSphere_Ecommerce_DB

USE ShopSphere_Ecommerce_DB;

-- Unique constraint on (source_system, source_order_id)
SET @s = IF((SELECT COUNT(*) FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS WHERE TABLE_SCHEMA='ShopSphere_Ecommerce_DB' AND TABLE_NAME='Orders' AND CONSTRAINT_NAME='uq_orders_source') = 0,
  'ALTER TABLE Orders ADD CONSTRAINT uq_orders_source UNIQUE (source_system, source_order_id)', 'SELECT 1');
PREPARE stmt FROM @s; EXECUTE stmt; DEALLOCATE PREPARE stmt;

-- Foreign key constraints
SET @s = IF((SELECT COUNT(*) FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS WHERE TABLE_SCHEMA='ShopSphere_Ecommerce_DB' AND TABLE_NAME='Orders' AND CONSTRAINT_NAME='fk_orders_customer') = 0,
  'ALTER TABLE Orders ADD CONSTRAINT fk_orders_customer FOREIGN KEY (customer_id) REFERENCES Customers(customer_id) ON UPDATE CASCADE ON DELETE SET NULL', 'SELECT 1');
PREPARE stmt FROM @s; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @s = IF((SELECT COUNT(*) FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS WHERE TABLE_SCHEMA='ShopSphere_Ecommerce_DB' AND TABLE_NAME='Order_Items' AND CONSTRAINT_NAME='fk_items_order') = 0,
  'ALTER TABLE Order_Items ADD CONSTRAINT fk_items_order FOREIGN KEY (order_id) REFERENCES Orders(order_id) ON UPDATE CASCADE ON DELETE CASCADE', 'SELECT 1');
PREPARE stmt FROM @s; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @s = IF((SELECT COUNT(*) FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS WHERE TABLE_SCHEMA='ShopSphere_Ecommerce_DB' AND TABLE_NAME='Order_Items' AND CONSTRAINT_NAME='fk_items_product') = 0,
  'ALTER TABLE Order_Items ADD CONSTRAINT fk_items_product FOREIGN KEY (product_id) REFERENCES Products(product_id) ON UPDATE CASCADE ON DELETE SET NULL', 'SELECT 1');
PREPARE stmt FROM @s; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @s = IF((SELECT COUNT(*) FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS WHERE TABLE_SCHEMA='ShopSphere_Ecommerce_DB' AND TABLE_NAME='Payments' AND CONSTRAINT_NAME='fk_payments_order') = 0,
  'ALTER TABLE Payments ADD CONSTRAINT fk_payments_order FOREIGN KEY (order_id) REFERENCES Orders(order_id) ON UPDATE CASCADE ON DELETE SET NULL', 'SELECT 1');
PREPARE stmt FROM @s; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @s = IF((SELECT COUNT(*) FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS WHERE TABLE_SCHEMA='ShopSphere_Ecommerce_DB' AND TABLE_NAME='Deliveries' AND CONSTRAINT_NAME='fk_deliveries_order') = 0,
  'ALTER TABLE Deliveries ADD CONSTRAINT fk_deliveries_order FOREIGN KEY (order_id) REFERENCES Orders(order_id) ON UPDATE CASCADE ON DELETE SET NULL', 'SELECT 1');
PREPARE stmt FROM @s; EXECUTE stmt; DEALLOCATE PREPARE stmt;

-- Check constraints (MySQL 8.0.16+)
SET @s = IF((SELECT COUNT(*) FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS WHERE TABLE_SCHEMA='ShopSphere_Ecommerce_DB' AND TABLE_NAME='Products' AND CONSTRAINT_NAME='chk_products_price') = 0,
  'ALTER TABLE Products ADD CONSTRAINT chk_products_price CHECK (unit_price IS NULL OR unit_price >= 0)', 'SELECT 1');
PREPARE stmt FROM @s; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @s = IF((SELECT COUNT(*) FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS WHERE TABLE_SCHEMA='ShopSphere_Ecommerce_DB' AND TABLE_NAME='Products' AND CONSTRAINT_NAME='chk_products_stock') = 0,
  'ALTER TABLE Products ADD CONSTRAINT chk_products_stock CHECK (stock_quantity IS NULL OR stock_quantity >= 0)', 'SELECT 1');
PREPARE stmt FROM @s; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @s = IF((SELECT COUNT(*) FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS WHERE TABLE_SCHEMA='ShopSphere_Ecommerce_DB' AND TABLE_NAME='Orders' AND CONSTRAINT_NAME='chk_orders_status') = 0,
  'ALTER TABLE Orders ADD CONSTRAINT chk_orders_status CHECK (order_status IN (''placed'',''confirmed'',''processing'',''shipped'',''delivered'',''cancelled'',''returned'',''pending''))', 'SELECT 1');
PREPARE stmt FROM @s; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @s = IF((SELECT COUNT(*) FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS WHERE TABLE_SCHEMA='ShopSphere_Ecommerce_DB' AND TABLE_NAME='Orders' AND CONSTRAINT_NAME='chk_orders_total') = 0,
  'ALTER TABLE Orders ADD CONSTRAINT chk_orders_total CHECK (total_amount IS NULL OR total_amount >= 0)', 'SELECT 1');
PREPARE stmt FROM @s; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @s = IF((SELECT COUNT(*) FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS WHERE TABLE_SCHEMA='ShopSphere_Ecommerce_DB' AND TABLE_NAME='Order_Items' AND CONSTRAINT_NAME='chk_items_qty') = 0,
  'ALTER TABLE Order_Items ADD CONSTRAINT chk_items_qty CHECK (quantity IS NULL OR quantity > 0)', 'SELECT 1');
PREPARE stmt FROM @s; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @s = IF((SELECT COUNT(*) FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS WHERE TABLE_SCHEMA='ShopSphere_Ecommerce_DB' AND TABLE_NAME='Order_Items' AND CONSTRAINT_NAME='chk_items_price') = 0,
  'ALTER TABLE Order_Items ADD CONSTRAINT chk_items_price CHECK (unit_price IS NULL OR unit_price >= 0)', 'SELECT 1');
PREPARE stmt FROM @s; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @s = IF((SELECT COUNT(*) FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS WHERE TABLE_SCHEMA='ShopSphere_Ecommerce_DB' AND TABLE_NAME='Order_Items' AND CONSTRAINT_NAME='chk_items_amount') = 0,
  'ALTER TABLE Order_Items ADD CONSTRAINT chk_items_amount CHECK (line_amount IS NULL OR line_amount >= 0)', 'SELECT 1');
PREPARE stmt FROM @s; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @s = IF((SELECT COUNT(*) FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS WHERE TABLE_SCHEMA='ShopSphere_Ecommerce_DB' AND TABLE_NAME='Payments' AND CONSTRAINT_NAME='chk_payments_amount') = 0,
  'ALTER TABLE Payments ADD CONSTRAINT chk_payments_amount CHECK (payment_amount IS NULL OR payment_amount >= 0)', 'SELECT 1');
PREPARE stmt FROM @s; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @s = IF((SELECT COUNT(*) FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS WHERE TABLE_SCHEMA='ShopSphere_Ecommerce_DB' AND TABLE_NAME='Payments' AND CONSTRAINT_NAME='chk_payments_status') = 0,
  'ALTER TABLE Payments ADD CONSTRAINT chk_payments_status CHECK (payment_status IN (''successful'',''failed'',''pending'',''refunded''))', 'SELECT 1');
PREPARE stmt FROM @s; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @s = IF((SELECT COUNT(*) FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS WHERE TABLE_SCHEMA='ShopSphere_Ecommerce_DB' AND TABLE_NAME='Deliveries' AND CONSTRAINT_NAME='chk_deliveries_status') = 0,
  'ALTER TABLE Deliveries ADD CONSTRAINT chk_deliveries_status CHECK (delivery_status IN (''pending'',''dispatched'',''in_transit'',''delivered'',''returned'',''failed''))', 'SELECT 1');
PREPARE stmt FROM @s; EXECUTE stmt; DEALLOCATE PREPARE stmt;

SET @s = IF((SELECT COUNT(*) FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS WHERE TABLE_SCHEMA='ShopSphere_Ecommerce_DB' AND TABLE_NAME='Deliveries' AND CONSTRAINT_NAME='chk_deliveries_chronology') = 0,
  'ALTER TABLE Deliveries ADD CONSTRAINT chk_deliveries_chronology CHECK (dispatch_date IS NULL OR delivery_date IS NULL OR delivery_date >= dispatch_date)', 'SELECT 1');
PREPARE stmt FROM @s; EXECUTE stmt; DEALLOCATE PREPARE stmt;
