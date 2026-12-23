    CREATE DATABASE ShopSphere_Ecommerce_DB;

    USE ShopSphere_Ecommerce_DB;


    USE ShopSphere_Ecommerce_DB;

CREATE TABLE Customers (
    customer_id VARCHAR(20) PRIMARY KEY,
    customer_name VARCHAR(100),
    email VARCHAR(150),
    mobile_number VARCHAR(20),
    city VARCHAR(100),
    registration_date VARCHAR(20)
);

CREATE TABLE Products (
    product_id VARCHAR(20) PRIMARY KEY,
    product_name VARCHAR(150),
    category VARCHAR(100),
    brand VARCHAR(100),
    unit_price DECIMAL(12,2),
    stock_quantity INT
);

CREATE TABLE Orders (
    order_id VARCHAR(50) PRIMARY KEY,
    source_system VARCHAR(30),
    source_order_id VARCHAR(50),
    customer_id VARCHAR(20),
    product_id VARCHAR(20),
    order_date VARCHAR(20),
    quantity INT,
    unit_price DECIMAL(12,2),
    order_amount DECIMAL(12,2),
    order_status VARCHAR(30)
);

CREATE TABLE Order_Items (
    order_item_id VARCHAR(50) PRIMARY KEY,
    order_id VARCHAR(50),
    product_id VARCHAR(20),
    quantity INT,
    unit_price DECIMAL(12,2),
    line_amount DECIMAL(12,2)
);

CREATE TABLE Payments (
    payment_id VARCHAR(30) PRIMARY KEY,
    order_id VARCHAR(50),
    order_reference_raw VARCHAR(50),
    payment_date VARCHAR(20),
    payment_method VARCHAR(50),
    payment_amount DECIMAL(12,2),
    payment_status VARCHAR(30)
);

CREATE TABLE Deliveries (
    delivery_id VARCHAR(30) PRIMARY KEY,
    order_id VARCHAR(50),
    order_reference_raw VARCHAR(50),
    courier_partner VARCHAR(100),
    dispatch_date VARCHAR(20),
    delivery_date VARCHAR(20),
    delivery_status VARCHAR(30)
);

USE ShopSphere_Ecommerce_DB;

CREATE TABLE IF NOT EXISTS Customers (
    customer_id VARCHAR(20) PRIMARY KEY,
    customer_name VARCHAR(100),
    email VARCHAR(150),
    mobile_number VARCHAR(20),
    city VARCHAR(100),
    registration_date VARCHAR(20)
);

CREATE TABLE IF NOT EXISTS Products (
    product_id VARCHAR(20) PRIMARY KEY,
    product_name VARCHAR(150),
    category VARCHAR(100),
    brand VARCHAR(100),
    unit_price DECIMAL(12,2),
    stock_quantity INT
);

CREATE TABLE IF NOT EXISTS Orders (
    order_id VARCHAR(50) PRIMARY KEY,
    source_system VARCHAR(30),
    source_order_id VARCHAR(50),
    customer_id VARCHAR(20),
    product_id VARCHAR(20),
    order_date VARCHAR(20),
    quantity INT,
    unit_price DECIMAL(12,2),
    order_amount DECIMAL(12,2),
    order_status VARCHAR(30)
);

CREATE TABLE IF NOT EXISTS Order_Items (
    order_item_id VARCHAR(50) PRIMARY KEY,
    order_id VARCHAR(50),
    product_id VARCHAR(20),
    quantity INT,
    unit_price DECIMAL(12,2),
    line_amount DECIMAL(12,2)
);

SHOW TABLES;

SHOW VARIABLES LIKE 'local_infile';

SET GLOBAL local_infile = 1;

USE ShopSphere_Ecommerce_DB;





USE ShopSphere_Ecommerce_DB;


SELECT 'Customers' AS table_name, COUNT(*) AS total_records
FROM Customers

UNION ALL

SELECT 'Products', COUNT(*) FROM Products

UNION ALL

SELECT 'Orders', COUNT(*) FROM Orders

UNION ALL

SELECT 'Order_Items', COUNT(*) FROM Order_Items

UNION ALL

SELECT 'Payments', COUNT(*) FROM Payments

UNION ALL

SELECT 'Deliveries', COUNT(*) FROM Deliveries;