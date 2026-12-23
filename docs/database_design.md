# MySQL Database Design Document (`ShopSphere_Ecommerce_DB`)

## 1. Environment & Network Configuration
- **Engine:** MySQL 8.0 (`mysql:8.0` Docker image)
- **Container Name:** `shopsphere-mysql`
- **Persistent Volume:** `shopsphere_mysql_data` mounted to `/var/lib/mysql`
- **Host Binding & Port:** `127.0.0.1:${MYSQL_HOST_PORT:-3308}` -> container port `3306`
  - **Port Verification:** Host port `3306` is occupied by local `MySQL80` Windows service and port `3307` is occupied by `banking_transaction_mysql` container. Port `3308` was verified unused and not in Windows TCP excluded ranges.
- **Database Name:** `ShopSphere_Ecommerce_DB`
- **Staging / Audit Schema:** `ShopSphere_Staging` (keeps `ShopSphere_Ecommerce_DB` clean with the exact six core business tables while providing staging tables and `etl_batch_audit`).
- **Charset / Collation:** `utf8mb4` / `utf8mb4_0900_ai_ci`
- **Timezone:** `Asia/Kolkata`

## 2. Entity-Relationship Model (Six Core Tables)
```
Customers (1) ──────< Orders (N) >────── (1..N) Order_Items >────── (1) Products
                         │
                         ├──────< Payments (0..N, nullable FK for orphans)
                         └──────< Deliveries (0..N, nullable FK for orphans)
```

### Core Table Specifications
1. **`Customers`** (`customer_id` PK)
   - `customer_id VARCHAR(20) PK`, `customer_name VARCHAR(150) NOT NULL`, `email VARCHAR(255) NULL`, `mobile_number VARCHAR(20) NULL`, `city VARCHAR(100) NULL`, `registration_date DATE NULL`, `record_hash CHAR(64) NOT NULL`, `created_at`, `updated_at`
   - Indexes: `idx_customers_city`, `idx_customers_mobile`, `idx_customers_email`
2. **`Products`** (`product_id` PK)
   - `product_id VARCHAR(20) PK`, `product_name VARCHAR(200) NOT NULL`, `category VARCHAR(100) NULL`, `brand VARCHAR(100) NULL`, `unit_price DECIMAL(12,2) NULL`, `stock_quantity INT NULL`, `record_hash CHAR(64) NOT NULL`, `created_at`, `updated_at`
   - Checks: `unit_price >= 0`, `stock_quantity >= 0`
   - Indexes: `idx_products_category`, `idx_products_brand`, `idx_products_stock`
3. **`Orders`** (`order_id` PK, `uq_orders_source (source_system, source_order_id)`)
   - `order_id VARCHAR(40) PK`, `source_order_id VARCHAR(40) NOT NULL`, `customer_id VARCHAR(20) NULL` (FK -> `Customers.customer_id`), `source_system ENUM('website','mobile') NOT NULL`, `order_date DATE NOT NULL`, `order_status VARCHAR(30) NOT NULL`, `total_amount DECIMAL(14,2) NULL`, `record_hash CHAR(64) NOT NULL`, `created_at`, `updated_at`
   - Checks: valid canonical `order_status`, `total_amount >= 0`
   - Indexes: `idx_orders_customer`, `idx_orders_date`, `idx_orders_status`, `idx_orders_source_date`
4. **`Order_Items`** (`order_item_id` PK)
   - `order_item_id VARCHAR(60) PK`, `order_id VARCHAR(40) NOT NULL` (FK -> `Orders.order_id`), `product_id VARCHAR(20) NULL` (FK -> `Products.product_id`), `quantity INT NULL`, `unit_price DECIMAL(12,2) NULL`, `line_amount DECIMAL(14,2) NULL`, `record_hash CHAR(64) NOT NULL`, `created_at`, `updated_at`
   - Checks: `quantity > 0`, `unit_price >= 0`, `line_amount >= 0`
   - Indexes: `idx_items_order`, `idx_items_product`
5. **`Payments`** (`payment_id` PK)
   - `payment_id VARCHAR(30) PK`, `order_id VARCHAR(40) NULL` (FK -> `Orders.order_id`), `order_reference_raw VARCHAR(40) NOT NULL`, `payment_date DATE NULL`, `payment_method VARCHAR(50) NULL`, `payment_amount DECIMAL(14,2) NULL`, `payment_status VARCHAR(30) NOT NULL`, `record_hash CHAR(64) NOT NULL`, `created_at`, `updated_at`
   - Checks: `payment_amount >= 0`, valid `payment_status`
   - Indexes: `idx_payments_order`, `idx_payments_status`, `idx_payments_date`, `idx_payments_order_ref_raw`
6. **`Deliveries`** (`delivery_id` PK)
   - `delivery_id VARCHAR(30) PK`, `order_id VARCHAR(40) NULL` (FK -> `Orders.order_id`), `order_reference_raw VARCHAR(40) NOT NULL`, `courier_partner VARCHAR(100) NULL`, `dispatch_date DATE NULL`, `delivery_date DATE NULL`, `delivery_status VARCHAR(30) NOT NULL`, `record_hash CHAR(64) NOT NULL`, `created_at`, `updated_at`
   - Checks: valid `delivery_status`, `delivery_date >= dispatch_date`
   - Indexes: `idx_deliveries_order`, `idx_deliveries_status`, `idx_deliveries_courier`, `idx_deliveries_order_ref_raw`

## 3. Idempotent Incremental Loading & Change Detection
Because the raw source files lack an `updated_at` column:
1. Python loaders read each cleaned CSV, convert empty strings strictly to `SQL NULL`, and compute a deterministic SHA-256 `record_hash` over every business field.
2. Rows are staged in `ShopSphere_Staging.stg_*` tagged with a unique `batch_id`.
3. The SQL merge scripts (`sql/load/load_*.sql`) execute `INSERT INTO ... SELECT ... ON DUPLICATE KEY UPDATE` where column updates fire **only** when `target.record_hash <> staged.record_hash`.
4. Re-running the loader with unchanged data results in `inserted=0, updated=0, unchanged=N` across all tables and triggers zero duplicate insertions.
5. `ShopSphere_Staging.etl_batch_audit` persists batch-level counts (`rows_staged`, `rows_inserted`, `rows_updated`, `rows_unchanged`, `rows_failed`, `status`, timestamps).
6. In production, if upstream sources provide an `updated_at` watermark or CDC feed, staging queries can filter incrementally by watermark before applying the exact same hash-checked upsert.

## 4. Handling Unmatched References & Anomalies Safely
- Unknown customer references (`WEB-WEB1011`, `MOB-MOB2011`), unknown product references (`WEB-WEB1012-01`, `MOB-MOB2012-01`), orphan payments (`PAY9999`), orphan deliveries (`DEL9999`), and invalid numeric/date fields (`WEB-WEB1022` price, `MOB-MOB2019` price, `PAY0053` amount, `PROD112` stock, `DEL0056` delivery_date) are stored as `SQL NULL` rather than guessed or fabricated values, while full raw evidence stays in `data/quarantine/rejected_records.csv`.
- Payment discrepancies (`WEB-WEB1008` ₹500, `MOB-MOB2008` ₹200) are preserved intact for Member 5 reconciliation.

## 5. Member 5 Handover Interface
- Read-only / analytics access uses `.env` host `127.0.0.1`, port `3308`, database `ShopSphere_Ecommerce_DB`.
- Core reusable analytics queries (Queries 01–16) are provided in `sql/analytics/core_kpis.sql`.
