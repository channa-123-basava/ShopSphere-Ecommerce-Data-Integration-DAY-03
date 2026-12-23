-- ShopSphere shared MySQL 8.0 schema contract
-- Database name and core table names are fixed by the challenge brief.
CREATE DATABASE IF NOT EXISTS ShopSphere_Ecommerce_DB
  CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
USE ShopSphere_Ecommerce_DB;

CREATE TABLE IF NOT EXISTS Customers (
  customer_id VARCHAR(20) PRIMARY KEY,
  customer_name VARCHAR(150) NOT NULL,
  email VARCHAR(255) NULL,
  mobile_number VARCHAR(20) NULL,
  city VARCHAR(100) NULL,
  registration_date DATE NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  INDEX idx_customers_city (city),
  INDEX idx_customers_mobile (mobile_number)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS Products (
  product_id VARCHAR(20) PRIMARY KEY,
  product_name VARCHAR(200) NOT NULL,
  category VARCHAR(100) NULL,
  brand VARCHAR(100) NULL,
  unit_price DECIMAL(12,2) NULL,
  stock_quantity INT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  INDEX idx_products_category (category),
  INDEX idx_products_stock (stock_quantity)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS Orders (
  order_id VARCHAR(40) PRIMARY KEY,
  source_system ENUM('website','mobile') NOT NULL,
  source_order_id VARCHAR(40) NOT NULL,
  customer_id VARCHAR(20) NULL,
  order_date DATE NOT NULL,
  order_status VARCHAR(30) NOT NULL,
  record_hash CHAR(64) NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uq_orders_source (source_system, source_order_id),
  INDEX idx_orders_date (order_date),
  INDEX idx_orders_status (order_status),
  INDEX idx_orders_source_date (source_system, order_date),
  CONSTRAINT fk_orders_customer FOREIGN KEY (customer_id) REFERENCES Customers(customer_id) ON UPDATE CASCADE ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS Order_Items (
  order_item_id VARCHAR(60) PRIMARY KEY,
  order_id VARCHAR(40) NOT NULL,
  product_id VARCHAR(20) NULL,
  quantity INT NULL,
  unit_price DECIMAL(12,2) NULL,
  line_amount DECIMAL(14,2) NULL,
  CONSTRAINT fk_items_order FOREIGN KEY (order_id) REFERENCES Orders(order_id) ON UPDATE CASCADE ON DELETE CASCADE,
  CONSTRAINT fk_items_product FOREIGN KEY (product_id) REFERENCES Products(product_id) ON UPDATE CASCADE ON DELETE SET NULL,
  INDEX idx_items_product (product_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS Payments (
  payment_id VARCHAR(30) PRIMARY KEY,
  order_id VARCHAR(40) NULL,
  order_reference_raw VARCHAR(40) NOT NULL,
  payment_date DATE NULL,
  payment_method VARCHAR(50) NULL,
  payment_amount DECIMAL(14,2) NULL,
  payment_status VARCHAR(30) NOT NULL,
  record_hash CHAR(64) NULL,
  CONSTRAINT fk_payments_order FOREIGN KEY (order_id) REFERENCES Orders(order_id) ON UPDATE CASCADE ON DELETE SET NULL,
  INDEX idx_payments_order (order_id),
  INDEX idx_payments_status (payment_status),
  INDEX idx_payments_date (payment_date)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS Deliveries (
  delivery_id VARCHAR(30) PRIMARY KEY,
  order_id VARCHAR(40) NULL,
  order_reference_raw VARCHAR(40) NOT NULL,
  courier_partner VARCHAR(100) NULL,
  dispatch_date DATE NULL,
  delivery_date DATE NULL,
  delivery_status VARCHAR(30) NOT NULL,
  record_hash CHAR(64) NULL,
  CONSTRAINT fk_deliveries_order FOREIGN KEY (order_id) REFERENCES Orders(order_id) ON UPDATE CASCADE ON DELETE SET NULL,
  INDEX idx_deliveries_order (order_id),
  INDEX idx_deliveries_status (delivery_status)
) ENGINE=InnoDB;

-- Keep unknown customer/product/order references auditable: use NULL FK where permitted
-- and write the rejected/unmatched source row plus reason to data/quarantine/.
-- Loaders must be idempotent and must not create a second order for the same source key.
