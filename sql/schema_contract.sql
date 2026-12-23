-- ShopSphere shared MySQL 8.0 schema contract
-- Database name and six core business tables are fixed by the challenge brief.
-- Updated consistently with total_amount, record_hash change detection, and staging audit.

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
  record_hash CHAR(64) NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  INDEX idx_customers_city (city),
  INDEX idx_customers_mobile (mobile_number),
  INDEX idx_customers_email (email)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS Products (
  product_id VARCHAR(20) PRIMARY KEY,
  product_name VARCHAR(200) NOT NULL,
  category VARCHAR(100) NULL,
  brand VARCHAR(100) NULL,
  unit_price DECIMAL(12,2) NULL,
  stock_quantity INT NULL,
  record_hash CHAR(64) NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  INDEX idx_products_category (category),
  INDEX idx_products_brand (brand),
  INDEX idx_products_stock (stock_quantity),
  CONSTRAINT chk_products_price CHECK (unit_price IS NULL OR unit_price >= 0),
  CONSTRAINT chk_products_stock CHECK (stock_quantity IS NULL OR stock_quantity >= 0)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS Orders (
  order_id VARCHAR(40) PRIMARY KEY,
  source_order_id VARCHAR(40) NOT NULL,
  customer_id VARCHAR(20) NULL,
  source_system ENUM('website','mobile') NOT NULL,
  order_date DATE NOT NULL,
  order_status VARCHAR(30) NOT NULL,
  total_amount DECIMAL(14,2) NULL,
  record_hash CHAR(64) NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uq_orders_source (source_system, source_order_id),
  INDEX idx_orders_customer (customer_id),
  INDEX idx_orders_date (order_date),
  INDEX idx_orders_status (order_status),
  INDEX idx_orders_source_date (source_system, order_date),
  CONSTRAINT fk_orders_customer FOREIGN KEY (customer_id)
    REFERENCES Customers(customer_id) ON UPDATE CASCADE ON DELETE SET NULL,
  CONSTRAINT chk_orders_status CHECK (
    order_status IN ('placed','confirmed','processing','shipped','delivered','cancelled','returned','pending')
  ),
  CONSTRAINT chk_orders_total CHECK (total_amount IS NULL OR total_amount >= 0)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS Order_Items (
  order_item_id VARCHAR(60) PRIMARY KEY,
  order_id VARCHAR(40) NOT NULL,
  product_id VARCHAR(20) NULL,
  quantity INT NULL,
  unit_price DECIMAL(12,2) NULL,
  line_amount DECIMAL(14,2) NULL,
  record_hash CHAR(64) NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  INDEX idx_items_order (order_id),
  INDEX idx_items_product (product_id),
  CONSTRAINT fk_items_order FOREIGN KEY (order_id)
    REFERENCES Orders(order_id) ON UPDATE CASCADE ON DELETE CASCADE,
  CONSTRAINT fk_items_product FOREIGN KEY (product_id)
    REFERENCES Products(product_id) ON UPDATE CASCADE ON DELETE SET NULL,
  CONSTRAINT chk_items_qty CHECK (quantity IS NULL OR quantity > 0),
  CONSTRAINT chk_items_price CHECK (unit_price IS NULL OR unit_price >= 0),
  CONSTRAINT chk_items_amount CHECK (line_amount IS NULL OR line_amount >= 0)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS Payments (
  payment_id VARCHAR(30) PRIMARY KEY,
  order_id VARCHAR(40) NULL,
  order_reference_raw VARCHAR(40) NOT NULL,
  payment_date DATE NULL,
  payment_method VARCHAR(50) NULL,
  payment_amount DECIMAL(14,2) NULL,
  payment_status VARCHAR(30) NOT NULL,
  record_hash CHAR(64) NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  INDEX idx_payments_order (order_id),
  INDEX idx_payments_status (payment_status),
  INDEX idx_payments_date (payment_date),
  INDEX idx_payments_order_ref_raw (order_reference_raw),
  CONSTRAINT fk_payments_order FOREIGN KEY (order_id)
    REFERENCES Orders(order_id) ON UPDATE CASCADE ON DELETE SET NULL,
  CONSTRAINT chk_payments_amount CHECK (payment_amount IS NULL OR payment_amount >= 0),
  CONSTRAINT chk_payments_status CHECK (
    payment_status IN ('successful','failed','pending','refunded')
  )
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS Deliveries (
  delivery_id VARCHAR(30) PRIMARY KEY,
  order_id VARCHAR(40) NULL,
  order_reference_raw VARCHAR(40) NOT NULL,
  courier_partner VARCHAR(100) NULL,
  dispatch_date DATE NULL,
  delivery_date DATE NULL,
  delivery_status VARCHAR(30) NOT NULL,
  record_hash CHAR(64) NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  INDEX idx_deliveries_order (order_id),
  INDEX idx_deliveries_status (delivery_status),
  INDEX idx_deliveries_courier (courier_partner),
  INDEX idx_deliveries_order_ref_raw (order_reference_raw),
  CONSTRAINT fk_deliveries_order FOREIGN KEY (order_id)
    REFERENCES Orders(order_id) ON UPDATE CASCADE ON DELETE SET NULL,
  CONSTRAINT chk_deliveries_status CHECK (
    delivery_status IN ('pending','dispatched','in_transit','delivered','returned','failed')
  ),
  CONSTRAINT chk_deliveries_chronology CHECK (
    dispatch_date IS NULL OR delivery_date IS NULL OR delivery_date >= dispatch_date
  )
) ENGINE=InnoDB;
