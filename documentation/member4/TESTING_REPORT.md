# ShopSphere Member 4 — MySQL Database Testing Report & Output Evidence

> **Project:** ShopSphere — E-Commerce Data Integration Challenge (Day 03)
> **Prepared by:** Mohammad Siddiq Shaik (`HCLTFP2261308`)
> **Role:** Database Engineer / Member 4 (+ GitHub Repository Coordination)
> **Live Verification Timestamp:** `2026-12-23 11:57:18 UTC` (`2026-12-23 17:27 IST`)
> **Environment:** MySQL `8.0.46` in Docker (`shopsphere-mysql`), `127.0.0.1:3308 -> 3306/tcp`, persistent volume `shopsphere_mysql_data`
> **Databases:** `ShopSphere_Ecommerce_DB` (6 core tables, 26 views) & `ShopSphere_Staging` (7 staging/audit tables)
> **Overall Test Status:** **PASS** — `38/38` DB validation checks passed | `12/12` pytest tests passed (`4.80s`) | `0` FK / duplicate violations

---

## 1. Quick Links (GitHub Repository & Reports)

| Resource | GitHub Link |
|---|---|
| **Repository Root (`main`)** | https://github.com/channa-123-basava/ShopSphere-Ecommerce-Data-Integration-DAY-03 |
| **Member 4 Folder (`documentation/member4/`)** | https://github.com/channa-123-basava/ShopSphere-Ecommerce-Data-Integration-DAY-03/tree/main/documentation/member4 |
| **Member 4 Word Documentation (`.docx`)** | https://github.com/channa-123-basava/ShopSphere-Ecommerce-Data-Integration-DAY-03/blob/main/documentation/member4/ShopSphere_Member4_SQL_Database_Documentation.docx |
| **Member 4 PDF Report (`.pdf`)** | https://github.com/channa-123-basava/ShopSphere-Ecommerce-Data-Integration-DAY-03/blob/main/documentation/member4/ShopSphere_Member4_SQL_Database_siddiq_report.pdf |
| **Output Screenshots Folder** | https://github.com/channa-123-basava/ShopSphere-Ecommerce-Data-Integration-DAY-03/tree/main/documentation/member4/output_screenshots |
| **Database Validation Report (existing team artifact)** | https://github.com/channa-123-basava/ShopSphere-Ecommerce-Data-Integration-DAY-03/blob/main/reports/database/database_validation_report.md |
| **Database Validation CSV (38 checks)** | https://github.com/channa-123-basava/ShopSphere-Ecommerce-Data-Integration-DAY-03/blob/main/reports/database/database_validation_results.csv |
| **Core Analytics SQL Results (16 KPIs)** | https://github.com/channa-123-basava/ShopSphere-Ecommerce-Data-Integration-DAY-03/blob/main/reports/database/core_analytics_results.txt |
| **Latest Load Summary CSV (idempotency)** | https://github.com/channa-123-basava/ShopSphere-Ecommerce-Data-Integration-DAY-03/blob/main/reports/database/last_load_summary.csv |
| **Reconciliation Report (Member 5 / cross-stage)** | https://github.com/channa-123-basava/ShopSphere-Ecommerce-Data-Integration-DAY-03/blob/main/reports/reconciliation/reconciliation_report.md |
| **Pipeline Execution Summary (21/21 stages)** | https://github.com/channa-123-basava/ShopSphere-Ecommerce-Data-Integration-DAY-03/blob/main/reports/pipeline_execution_summary.md |
| **Final Audit Report** | https://github.com/channa-123-basava/ShopSphere-Ecommerce-Data-Integration-DAY-03/blob/main/reports/final_audit_report.md |
| **Database Design Spec** | https://github.com/channa-123-basava/ShopSphere-Ecommerce-Data-Integration-DAY-03/blob/main/docs/database_design.md |
| **Member 4 Contribution Summary** | https://github.com/channa-123-basava/ShopSphere-Ecommerce-Data-Integration-DAY-03/blob/main/docs/contributions/member4_contribution_report.md |

---

## 2. Executive Test Summary

| Test Suite / Check | Target | Result | Evidence |
|---|---|---|---|
| Docker & MySQL 8.0 Service | `shopsphere-mysql` (`127.0.0.1:3308 -> 3306/tcp`) | **PASS** — `running (healthy)`, MySQL `8.0.46`, `utf8mb4` | [Screenshot 01](output_screenshots/01_docker_mysql_status.png) |
| Schema & Database Objects | `ShopSphere_Ecommerce_DB` | **PASS** — `32` objects (`6` base tables + `11` BI views + `15` report views) | [Screenshot 02](output_screenshots/02_schema_tables_and_views.png) |
| Staging & Audit Schema | `ShopSphere_Staging` | **PASS** — `7` tables (`etl_batch_audit` + `6` `stg_*` tables) | [Screenshot 01](output_screenshots/01_docker_mysql_status.png) |
| Keys, FKs, Constraints & Duplicates | `INFORMATION_SCHEMA` + SQL validation scripts | **PASS** — `6` PK, `1` composite UNIQUE, `5` FK, `11` CHECK, `27` indexes, `0` violations | [Screenshot 03](output_screenshots/03_foreign_keys_and_indexes.png) |
| Record Counts & Amount Checks | `validate_record_counts.sql` + `validate_amounts.sql` | **PASS** — `25 / 12 / 70 / 70 / 69 / 69`, `0` formula mismatches, `2` payment mismatches preserved | [Screenshot 04](output_screenshots/04_record_counts_and_amounts.png) |
| Full Member 4 Validator | `src/database/validate_database.py` | **PASS** — `38/38` checks passed | [Screenshot 05](output_screenshots/05_database_validation_38_checks.png) |
| Pytest — Database Integration | `tests/test_database.py` | **PASS** — `5/5` passed (incl. FK/CHECK rollback & Docker restart persistence) | [Screenshot 06](output_screenshots/06_pytest_member4_and_acceptance.png) |
| Pytest — Challenge Acceptance Tests | `tests/test_acceptance.py` (Tests 1–7) | **PASS** — `7/7` passed (`12 passed in 4.80s` combined) | [Screenshot 06](output_screenshots/06_pytest_member4_and_acceptance.png) |
| EER Schema Diagram | Reverse-engineered live `INFORMATION_SCHEMA` | **PASS** — 6 core tables & 5 FK relationships documented | [Screenshot 07](output_screenshots/07_eer_schema_diagram.png) |
| Power BI Executive Overview | Live Power BI Desktop (`.pbip`) | **PASS** — Populated dashboard matches MySQL KPIs (`70`, `₹706.85K`, `₹723.56K`, `₹10.10K`, `25`, `30`) | [Screenshot 08](output_screenshots/08_powerbi_executive_overview_live.png) |

---

## 3. Core Table Record Counts & Source Split

| Table | Loaded Rows | Primary Key | Foreign Keys | Indexes (incl. PK/UK) |
|---|---:|---|---:|---:|
| `Customers` | 25 | `customer_id` | 0 | 4 |
| `Products` | 12 | `product_id` | 0 | 4 |
| `Orders` | 70 | `order_id` | 1 (`fk_orders_customer`) | 6 |
| `Order_Items` | 70 | `order_item_id` | 2 (`fk_items_order`, `fk_items_product`) | 3 |
| `Payments` | 69 | `payment_id` | 1 (`fk_payments_order`) | 5 |
| `Deliveries` | 69 | `delivery_id` | 1 (`fk_deliveries_order`) | 5 |

- **Website vs Mobile Split (`Orders`):** `website` = **40 orders** (`INR 200,722.00`), `mobile` = **30 orders** (`INR 506,129.00`).
- **Nullable FK / Anomaly Preservation (intentional, zero silent drops):**
  - `Orders.customer_id IS NULL`: `2`
  - `Order_Items.product_id IS NULL`: `2`
  - `Payments.order_id IS NULL` (orphan `PAY9999`): `1`
  - `Deliveries.order_id IS NULL` (orphan `DEL9999`): `1`

---

## 4. Constraint, Foreign Key & Duplicate Check Results

### 4.1 Foreign Keys & Unique Constraints
| Table | Column(s) | Constraint | References |
|---|---|---|---|
| `Orders` | `customer_id` | `fk_orders_customer` | `Customers(customer_id)` |
| `Orders` | `source_system, source_order_id` | `uq_orders_source` | Composite `UNIQUE` |
| `Order_Items` | `order_id` | `fk_items_order` | `Orders(order_id)` |
| `Order_Items` | `product_id` | `fk_items_product` | `Products(product_id)` |
| `Payments` | `order_id` | `fk_payments_order` | `Orders(order_id)` |
| `Deliveries` | `order_id` | `fk_deliveries_order` | `Orders(order_id)` |

### 4.2 SQL Validation Script Outputs
- `sql/validation/validate_foreign_keys.sql` — **0 violations** across all 5 checks (`orders_missing_customer_master`, `order_items_missing_order`, `order_items_missing_product_master`, `payments_missing_order_master`, `deliveries_missing_order_master`).
- `sql/validation/validate_duplicates.sql` — **0 duplicate key groups** across all 7 checks (`Customers.customer_id`, `Products.product_id`, `Orders.order_id`, `Orders.(source_system,source_order_id)`, `Order_Items.order_item_id`, `Payments.payment_id`, `Deliveries.delivery_id`).
- `sql/validation/validate_amounts.sql` — `line_amount_formula_mismatch = 0`, `order_total_vs_items_mismatch = 0`, `preserved_payment_mismatches = 2` (`MOB-MOB2008` diff `INR 200.00`, `WEB-WEB1008` diff `INR 500.00`).

---

## 5. Idempotency & Incremental Loading Proof (`ShopSphere_Staging.etl_batch_audit`)

Latest live audit records recorded during the test execution on `2026-12-23`:

| Batch ID | Table | Staged | Inserted | Updated | Unchanged | Status |
|---|---|---:|---:|---:|---:|---|
| `hourly_inc_20261223T115723Z_d7539daa` | `Customers` | 25 | 0 | **1** | 24 | `SUCCESS` |
| `shopsphere_20261223T115721Z_6ff6725f` | `Customers` | 25 | 0 | 0 | 25 | `SUCCESS` |
| `shopsphere_20261223T115721Z_6ff6725f` | `Products` | 12 | 0 | 0 | 12 | `SUCCESS` |
| `shopsphere_20261223T115721Z_6ff6725f` | `Orders` | 70 | 0 | 0 | 70 | `SUCCESS` |
| `shopsphere_20261223T115721Z_6ff6725f` | `Order_Items` | 70 | 0 | 0 | 70 | `SUCCESS` |
| `shopsphere_20261223T115721Z_6ff6725f` | `Payments` | 69 | 0 | 0 | 69 | `SUCCESS` |
| `shopsphere_20261223T115721Z_6ff6725f` | `Deliveries` | 69 | 0 | 0 | 69 | `SUCCESS` |

- `shopsphere_20261223T115721Z_6ff6725f` confirms **idempotent rerun** (`0 inserted`, `0 updated`, `100% unchanged` across all 6 core tables).
- `hourly_inc_20261223T115723Z_d7539daa` confirms **SHA-256 `record_hash` incremental update** (Test Case 7: only the single changed record `C002` was updated; the other 24 remained untouched).

---

## 6. Automated Pytest Suite Results (`12/12 PASSED`)

Command executed:

```powershell
python -m pytest tests/test_database.py tests/test_acceptance.py -v --tb=short
```

| Test | Status | Verification Scope |
|---|---|---|
| `tests/test_database.py::test_schema_fk_and_rollback_safety` | **PASSED** | Invalid FK & negative `unit_price` CHECK rollback leave zero rows |
| `tests/test_database.py::test_idempotent_reloading_no_duplicates` | **PASSED** | Double reload yields `0` inserts / `0` updates across all 6 tables |
| `tests/test_database.py::test_validate_database_passes` | **PASSED** | All `38/38` checks pass and exact counts match |
| `tests/test_database.py::test_docker_restart_persistence` | **PASSED** | `docker compose restart mysql` retains all `70` orders & items via volume |
| `tests/test_database.py::test_change_detection_updates_when_hash_changes` | **PASSED** | Stale hash on `C001` refreshes cleanly (`1` updated, `24` unchanged) |
| `tests/test_acceptance.py::test_case_01_customer_matching_no_false_merges` | **PASSED** | `C026 -> C003`; unknown `C999` / `9999999999` remain unmatched |
| `tests/test_acceptance.py::test_case_02_product_mapping` | **PASSED** | `PROD101` & `ITEM501 -> PROD101`; unknown IDs stay unmatched |
| `tests/test_acceptance.py::test_case_03_duplicate_order_prevention_on_reloads` | **PASSED** | Reload retains exactly `70` orders (`0` duplicates) |
| `tests/test_acceptance.py::test_case_04_payment_mismatch_5000_vs_4500_and_live_evidence` | **PASSED** | Synthetic INR `500` mismatch + live `WEB-WEB1008` (`500.00`) & `MOB-MOB2008` (`200.00`) |
| `tests/test_acceptance.py::test_case_05_paid_order_missing_delivery` | **PASSED** | Detects `WEB-WEB1016` (`PAY0015`, `INR 7,998.00`) |
| `tests/test_acceptance.py::test_case_06_cancelled_order_successful_payment` | **PASSED** | Detects all `12` cancelled orders with successful payments |
| `tests/test_acceptance.py::test_case_07_incremental_hourly_loading_processes_only_new_or_changed` | **PASSED** | Only modified `C002` is updated; `24` unchanged |

---

## 7. Full 38/38 Database Validation Checklist

| # | Check Name | Status | Detail |
|---:|---|---|---|
| 1 | `core_six_tables_exist` | **PASS** | `tables=['Customers', 'Deliveries', 'Order_Items', 'Orders', 'Payments', 'Products']` |
| 2 | `columns_Customers` | **PASS** | `missing=none` |
| 3 | `columns_Products` | **PASS** | `missing=none` |
| 4 | `columns_Orders` | **PASS** | `missing=none` |
| 5 | `columns_Order_Items` | **PASS** | `missing=none` |
| 6 | `columns_Payments` | **PASS** | `missing=none` |
| 7 | `columns_Deliveries` | **PASS** | `missing=none` |
| 8 | `pk_Customers` | **PASS** | `pk_count=1` |
| 9 | `pk_Products` | **PASS** | `pk_count=1` |
| 10 | `pk_Orders` | **PASS** | `pk_count=1` |
| 11 | `pk_Order_Items` | **PASS** | `pk_count=1` |
| 12 | `pk_Payments` | **PASS** | `pk_count=1` |
| 13 | `pk_Deliveries` | **PASS** | `pk_count=1` |
| 14 | `foreign_keys_declared` | **PASS** | `fk_count=5` |
| 15 | `count_Customers` | **PASS** | `actual=25, expected=25` |
| 16 | `count_Products` | **PASS** | `actual=12, expected=12` |
| 17 | `count_Orders` | **PASS** | `actual=70, expected=70` |
| 18 | `count_Order_Items` | **PASS** | `actual=70, expected=70` |
| 19 | `count_Payments` | **PASS** | `actual=69, expected=69` |
| 20 | `count_Deliveries` | **PASS** | `actual=69, expected=69` |
| 21 | `validate_foreign_keys.sql:orders_missing_customer_master` | **PASS** | `violations=0` |
| 22 | `validate_foreign_keys.sql:order_items_missing_order` | **PASS** | `violations=0` |
| 23 | `validate_foreign_keys.sql:order_items_missing_product_master` | **PASS** | `violations=0` |
| 24 | `validate_foreign_keys.sql:payments_missing_order_master` | **PASS** | `violations=0` |
| 25 | `validate_foreign_keys.sql:deliveries_missing_order_master` | **PASS** | `violations=0` |
| 26 | `validate_duplicates.sql:Customers.customer_id` | **PASS** | `violations=0` |
| 27 | `validate_duplicates.sql:Products.product_id` | **PASS** | `violations=0` |
| 28 | `validate_duplicates.sql:Orders.order_id` | **PASS** | `violations=0` |
| 29 | `validate_duplicates.sql:Orders.(source_system,source_order_id)` | **PASS** | `violations=0` |
| 30 | `validate_duplicates.sql:Order_Items.order_item_id` | **PASS** | `violations=0` |
| 31 | `validate_duplicates.sql:Payments.payment_id` | **PASS** | `violations=0` |
| 32 | `validate_duplicates.sql:Deliveries.delivery_id` | **PASS** | `violations=0` |
| 33 | `line_amount_formula_match` | **PASS** | `mismatches=0` |
| 34 | `order_total_matches_items` | **PASS** | `mismatches=0` |
| 35 | `payment_mismatches_preserved` | **PASS** | `preserved=2` |
| 36 | `source_system_split` | **PASS** | `split={'website': 40, 'mobile': 30}` |
| 37 | `nullable_fk_preservation` | **PASS** | `null_cust_orders=2, null_prod_items=2, orphan_pay=1, orphan_delv=1` |
| 38 | `core_analytics_16_queries` | **PASS** | `executed=16` |

---

## 8. Output Screenshots Gallery

### 01 — Docker Container & Live MySQL 8.0.46 Service Status
[Open on GitHub](https://github.com/channa-123-basava/ShopSphere-Ecommerce-Data-Integration-DAY-03/blob/main/documentation/member4/output_screenshots/01_docker_mysql_status.png)

![Docker Container and Live MySQL Status](output_screenshots/01_docker_mysql_status.png)

### 02 — `ShopSphere_Ecommerce_DB` Tables, Columns & BI Views (32 Objects)
[Open on GitHub](https://github.com/channa-123-basava/ShopSphere-Ecommerce-Data-Integration-DAY-03/blob/main/documentation/member4/output_screenshots/02_schema_tables_and_views.png)

![ShopSphere Schema Tables and Views](output_screenshots/02_schema_tables_and_views.png)

### 03 — Primary Keys, Foreign Keys, Unique Keys & Duplicate Checks
[Open on GitHub](https://github.com/channa-123-basava/ShopSphere-Ecommerce-Data-Integration-DAY-03/blob/main/documentation/member4/output_screenshots/03_foreign_keys_and_indexes.png)

![Foreign Keys Unique Keys and Duplicate Checks](output_screenshots/03_foreign_keys_and_indexes.png)

### 04 — Record Counts, Source Split, Amount Validation & Idempotency Audit
[Open on GitHub](https://github.com/channa-123-basava/ShopSphere-Ecommerce-Data-Integration-DAY-03/blob/main/documentation/member4/output_screenshots/04_record_counts_and_amounts.png)

![Record Counts Source Split and Batch Audit](output_screenshots/04_record_counts_and_amounts.png)

### 05 — Member 4 Database Validation Checklist (38/38 PASS)
[Open on GitHub](https://github.com/channa-123-basava/ShopSphere-Ecommerce-Data-Integration-DAY-03/blob/main/documentation/member4/output_screenshots/05_database_validation_38_checks.png)

![Database Validation 38 Checks PASS](output_screenshots/05_database_validation_38_checks.png)

### 06 — Live Pytest Suite: Member 4 Database & 7 Challenge Acceptance Tests (12/12 PASS)
[Open on GitHub](https://github.com/channa-123-basava/ShopSphere-Ecommerce-Data-Integration-DAY-03/blob/main/documentation/member4/output_screenshots/06_pytest_member4_and_acceptance.png)

![Pytest Member 4 and Acceptance Tests](output_screenshots/06_pytest_member4_and_acceptance.png)

### 07 — Reverse-Engineered Entity-Relationship (EER) Diagram
[Open on GitHub](https://github.com/channa-123-basava/ShopSphere-Ecommerce-Data-Integration-DAY-03/blob/main/documentation/member4/output_screenshots/07_eer_schema_diagram.png)

![ShopSphere EER Schema Diagram](output_screenshots/07_eer_schema_diagram.png)

### 08 — Live Power BI Desktop Executive Overview Dashboard
[Open on GitHub](https://github.com/channa-123-basava/ShopSphere-Ecommerce-Data-Integration-DAY-03/blob/main/documentation/member4/output_screenshots/08_powerbi_executive_overview_live.png)

![Live Power BI Desktop Executive Overview Dashboard](output_screenshots/08_powerbi_executive_overview_live.png)

> Uploaded from Power BI Desktop showing live populated visuals matching `ShopSphere_Ecommerce_DB` metrics (`Total Orders: 70`, `Gross Order Value: ₹706.85K`, `Successful Payment Amount: ₹723.56K`, `Average Order Value: ₹10.10K`, `Unique Customers: 25`, `Reconciliation Issue Count: 30`), all 10 Star Schema views + `_Measures`, and all 5+1 report tabs. Note: the top banner indicates pending query changes in the desktop session at capture time.

---

*Note: No passwords, API keys, `.env` values, or secrets appear in this report or in any screenshot. Existing team artifacts under `reports/` and `docs/` were preserved unmodified; timestamp-only side effects generated during pytest verification were restored cleanly.*
