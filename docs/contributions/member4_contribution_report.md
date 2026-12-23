# Individual Contribution Report — Member 4

- **Member:** Member 4 (Lead Database Architect & Integration Owner)
- **Assigned role:** MySQL Database Engineer
- **Branch:** `day03/member4-database`
- **Files/modules owned:** `sql/`, `src/database/`, `reports/database/`, `docs/database_design.md`, `docker-compose.yml`, `.env.example`, `tests/test_database.py`

## Task assigned
Inspect host ports/Docker environment and deploy MySQL 8.0 on a verified unused host port (excluding 3306 and 3307), design the six-table relational schema (`ShopSphere_Ecommerce_DB`) with PK/FK/UNIQUE/CHECK/indexes and staging/change-detection audit, build idempotent Python loaders, validate counts/relationships/persistence, and prepare 16 reusable core SQL KPI queries for Member 5.

## Work completed
- Audited active host listeners and Docker containers: confirmed `MySQL80` runs on `3306` and `banking_transaction_mysql` runs on `3307`; verified host port `3308` free and clear of Windows TCP exclusions.
- Configured Docker Compose (`127.0.0.1:${MYSQL_HOST_PORT:-3308}:3306`) with persistent volume `shopsphere_mysql_data`.
- Designed and applied `ShopSphere_Ecommerce_DB` (6 core tables) plus `ShopSphere_Staging` (`stg_*` + `etl_batch_audit`) using SHA-256 `record_hash` change detection.
- Built environment-driven Python configuration, transaction-safe connection utilities, parent-before-child idempotent loaders, 38-check database validator, and 16 fan-out-safe business KPI SQL queries.

## Python / SQL implementation
- **SQL DDL & Constraints:** `sql/schema_contract.sql`, `sql/schema/create_database.sql`, `sql/schema/create_tables.sql`, `sql/schema/indexes.sql`, `sql/schema/constraints.sql`
- **SQL Loads & Validation:** `sql/load/load_*.sql`, `sql/validation/validate_*.sql`
- **SQL Analytics:** `sql/analytics/core_kpis.sql` (16 queries)
- **Python Database Package:** `src/database/db_config.py`, `connection.py`, `create_database.py`, `create_tables.py`, `load_customers.py`, `load_products.py`, `load_orders.py`, `load_order_items.py`, `load_payments.py`, `load_deliveries.py`, `load_all_data.py`, `validate_database.py`

## Validation
- Loaded counts: `Customers=25`, `Products=12`, `Orders=70`, `Order_Items=70`, `Payments=69`, `Deliveries=69`.
- Rerun idempotency: `0` inserted, `0` updated, `100%` unchanged across all six tables.
- Executed `python src/database/validate_database.py` -> `38/38` checks PASS.
- Executed `pytest tests/test_database.py -v` -> `5 passed` (including FK/CHECK rollback safety, idempotency, Docker container restart persistence, and SHA-256 hash change detection).

## Problems faced and resolution
- **Issue 1:** Ports `3306` and `3307` were already occupied by `MySQL80` and `banking_transaction_mysql`. **Resolution:** Started Docker Desktop, scanned listening ports and Hyper-V excluded port ranges, verified `3308` free, and standardized `MYSQL_HOST_PORT=3308` across `.env`, `.env.example`, `docker-compose.yml`, Python, and docs.
- **Issue 2:** MySQL 8.0 uses `caching_sha2_password` by default, requiring `cryptography` for `PyMySQL`, and lacks `updated_at` in raw CSVs. **Resolution:** Added `cryptography` to `requirements.txt` and implemented SHA-256 `record_hash` change detection in `ShopSphere_Staging` with left-to-right safe `ON DUPLICATE KEY UPDATE` assignment order.

## GitHub evidence
- Commit: `d140b66` (`feat(database): implement Member 4 MySQL 8.0 schema, idempotent hash-upsert loaders, and 16 analytics KPIs`)
- Merge into integration branch: `0066d66`
