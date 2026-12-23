-- Create the six core ShopSphere business tables in ShopSphere_Ecommerce_DB
-- and supporting staging/audit tables in ShopSphere_Staging.

USE ShopSphere_Ecommerce_DB;

CREATE TABLE IF NOT EXISTS Customers (
  customer_id VARCHAR(20) NOT NULL,
  customer_name VARCHAR(150) NOT NULL,
  email VARCHAR(255) NULL,
  mobile_number VARCHAR(20) NULL,
  city VARCHAR(100) NULL,
  registration_date DATE NULL,
  record_hash CHAR(64) NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (customer_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS Products (
  product_id VARCHAR(20) NOT NULL,
  product_name VARCHAR(200) NOT NULL,
  category VARCHAR(100) NULL,
  brand VARCHAR(100) NULL,
  unit_price DECIMAL(12,2) NULL,
  stock_quantity INT NULL,
  record_hash CHAR(64) NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (product_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS Orders (
  order_id VARCHAR(40) NOT NULL,
  source_order_id VARCHAR(40) NOT NULL,
  customer_id VARCHAR(20) NULL,
  source_system ENUM('website','mobile') NOT NULL,
  order_date DATE NOT NULL,
  order_status VARCHAR(30) NOT NULL,
  total_amount DECIMAL(14,2) NULL,
  record_hash CHAR(64) NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (order_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS Order_Items (
  order_item_id VARCHAR(60) NOT NULL,
  order_id VARCHAR(40) NOT NULL,
  product_id VARCHAR(20) NULL,
  quantity INT NULL,
  unit_price DECIMAL(12,2) NULL,
  line_amount DECIMAL(14,2) NULL,
  record_hash CHAR(64) NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (order_item_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS Payments (
  payment_id VARCHAR(30) NOT NULL,
  order_id VARCHAR(40) NULL,
  order_reference_raw VARCHAR(40) NOT NULL,
  payment_date DATE NULL,
  payment_method VARCHAR(50) NULL,
  payment_amount DECIMAL(14,2) NULL,
  payment_status VARCHAR(30) NOT NULL,
  record_hash CHAR(64) NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (payment_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS Deliveries (
  delivery_id VARCHAR(30) NOT NULL,
  order_id VARCHAR(40) NULL,
  order_reference_raw VARCHAR(40) NOT NULL,
  courier_partner VARCHAR(100) NULL,
  dispatch_date DATE NULL,
  delivery_date DATE NULL,
  delivery_status VARCHAR(30) NOT NULL,
  record_hash CHAR(64) NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  PRIMARY KEY (delivery_id)
) ENGINE=InnoDB;

-- Supporting staging & batch-audit tables kept separate in ShopSphere_Staging
USE ShopSphere_Staging;

CREATE TABLE IF NOT EXISTS etl_batch_audit (
  audit_id BIGINT NOT NULL AUTO_INCREMENT,
  batch_id VARCHAR(64) NOT NULL,
  table_name VARCHAR(64) NOT NULL,
  source_file VARCHAR(255) NOT NULL,
  rows_staged INT NOT NULL DEFAULT 0,
  rows_inserted INT NOT NULL DEFAULT 0,
  rows_updated INT NOT NULL DEFAULT 0,
  rows_unchanged INT NOT NULL DEFAULT 0,
  rows_failed INT NOT NULL DEFAULT 0,
  status VARCHAR(30) NOT NULL,
  error_message TEXT NULL,
  started_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  completed_at TIMESTAMP NULL,
  PRIMARY KEY (audit_id),
  UNIQUE KEY uq_batch_table (batch_id, table_name),
  INDEX idx_audit_table_time (table_name, started_at)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS stg_customers (
  batch_id VARCHAR(64) NOT NULL,
  customer_id VARCHAR(20) NOT NULL,
  customer_name VARCHAR(150) NOT NULL,
  email VARCHAR(255) NULL,
  mobile_number VARCHAR(20) NULL,
  city VARCHAR(100) NULL,
  registration_date DATE NULL,
  record_hash CHAR(64) NOT NULL,
  ingested_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (batch_id, customer_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS stg_products (
  batch_id VARCHAR(64) NOT NULL,
  product_id VARCHAR(20) NOT NULL,
  product_name VARCHAR(200) NOT NULL,
  category VARCHAR(100) NULL,
  brand VARCHAR(100) NULL,
  unit_price DECIMAL(12,2) NULL,
  stock_quantity INT NULL,
  record_hash CHAR(64) NOT NULL,
  ingested_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (batch_id, product_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS stg_orders (
  batch_id VARCHAR(64) NOT NULL,
  order_id VARCHAR(40) NOT NULL,
  source_order_id VARCHAR(40) NOT NULL,
  customer_id VARCHAR(20) NULL,
  source_system ENUM('website','mobile') NOT NULL,
  order_date DATE NOT NULL,
  order_status VARCHAR(30) NOT NULL,
  total_amount DECIMAL(14,2) NULL,
  record_hash CHAR(64) NOT NULL,
  ingested_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (batch_id, order_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS stg_order_items (
  batch_id VARCHAR(64) NOT NULL,
  order_item_id VARCHAR(60) NOT NULL,
  order_id VARCHAR(40) NOT NULL,
  product_id VARCHAR(20) NULL,
  quantity INT NULL,
  unit_price DECIMAL(12,2) NULL,
  line_amount DECIMAL(14,2) NULL,
  record_hash CHAR(64) NOT NULL,
  ingested_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (batch_id, order_item_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS stg_payments (
  batch_id VARCHAR(64) NOT NULL,
  payment_id VARCHAR(30) NOT NULL,
  order_id VARCHAR(40) NULL,
  order_reference_raw VARCHAR(40) NOT NULL,
  payment_date DATE NULL,
  payment_method VARCHAR(50) NULL,
  payment_amount DECIMAL(14,2) NULL,
  payment_status VARCHAR(30) NOT NULL,
  record_hash CHAR(64) NOT NULL,
  ingested_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (batch_id, payment_id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS stg_deliveries (
  batch_id VARCHAR(64) NOT NULL,
  delivery_id VARCHAR(30) NOT NULL,
  order_id VARCHAR(40) NULL,
  order_reference_raw VARCHAR(40) NOT NULL,
  courier_partner VARCHAR(100) NULL,
  dispatch_date DATE NULL,
  delivery_date DATE NULL,
  delivery_status VARCHAR(30) NOT NULL,
  record_hash CHAR(64) NOT NULL,
  ingested_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (batch_id, delivery_id)
) ENGINE=InnoDB;
