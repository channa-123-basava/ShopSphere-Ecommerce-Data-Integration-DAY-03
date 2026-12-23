# ShopSphere E-Commerce Data Integration Platform — Final Client Handover Documentation

**Project:** Day 03 Hackathon — ShopSphere Unified E-Commerce Data Integration Platform  
**Database Engine:** MySQL 8.0.46 (`127.0.0.1:3308` -> `ShopSphere_Ecommerce_DB` + `ShopSphere_Staging`)  
**Pipeline Entrypoint:** `python run_pipeline.py` (21 sequential steps)  
**Dashboard Artifact:** `dashboard/powerbi/ShopSphere_Executive_Dashboard.pbip`

---

## 1. Business Problem and Proposed Solution
ShopSphere operates separate Website (`website_orders.csv`) and Mobile Application (`mobile_orders.csv`) order feeds alongside disconnected Customer Master (`customers.csv`), Product Master (`products.csv`), Payment Transactions (`payments.csv`), and Delivery Information (`deliveries.csv`) datasets. This fragmentation caused duplicated customers, inconsistent product codes (`PROD101` vs `ITEM501`), mixed date/status/phone formats, unflagged payment discrepancies, orphan transactions, and an inability to generate consolidated management reporting.

**Solution:** A deterministic, modular 5-member Python + MySQL 8.0 + Power BI platform that profiles raw feeds with SHA-256 verification, unifies Website and Mobile orders into canonical identifiers (`WEB-` / `MOB-`), cleans and quarantines anomalies without silent drops, loads six relational tables idempotently via SHA-256 `record_hash` change detection, executes 17 business reports and a 6-scenario reconciliation engine, and serves a 10-view Star Schema semantic model for Power BI.

---

## 2. System Architecture
See [`docs/architecture.md`](architecture.md) and [`docs/architecture_diagram.png`](architecture_diagram.png).
1. **Immutable Source & Contract Layer:** `data/raw/`, `data/reference/`, `data/MANIFEST.json`, `config/project_contract.yaml`.
2. **Profiling (Member 1):** `src/profiling/` -> `reports/profiling/`, `docs/source_data_profile.md`.
3. **Integration (Member 2):** `src/integration/` -> `data/processed/unified_orders.csv`, `integration_exceptions.csv`.
4. **Cleaning & Quarantine (Member 3):** `src/cleaning/` -> `data/cleaned/*_clean.csv`, `data/quarantine/rejected_records.csv`, `reports/data_quality/`.
5. **Central Warehouse (Member 4):** `sql/schema/`, `sql/load/`, `src/database/` -> `ShopSphere_Staging` + `ShopSphere_Ecommerce_DB`.
6. **Analytics, Reconciliation & BI (Member 5):** `src/analytics/`, `src/reconciliation/`, `sql/analytics/`, `sql/reconciliation/`, `sql/bi/`, `dashboard/powerbi/`.

---

## 3. Source Data Description
| Source Dataset | Raw Rows | Business Key | Key Characteristics & Known Anomalies |
|---|---:|---|---|
| `website_orders.csv` | 41 | `website_order_id` | 1 exact dup (`WEB1005`), `C026` alias, `C999`, `PROD999`, `WEB1022` `unit_price=N/A` |
| `mobile_orders.csv` | 31 | `mobile_order_id` | 1 exact dup (`MOB2005`), `ITEM501..512`, `9999999999`, `ITEM999`, `MOB2019` `selling_price=-50.00` |
| `customers.csv` | 26 | `customer_id` | `C026` shares mobile/name with `C003`, `C012` blank email, `C020` blank city |
| `products.csv` | 12 | `product_id` | `PROD112` `stock_quantity=N/A` |
| `payments.csv` | 70 | `payment_id` | 1 exact dup (`PAY0005`), `PAY0053` `-120.00`, `PAY9999` orphan (`WEB9999`) |
| `deliveries.csv` | 69 | `delivery_id` | `DEL0056` `delivery_date < dispatch_date`, `DEL9999` orphan (`MOB2999`) |

---

## 4. Source Data Profiling (Member 1)
Executed via `python src/profiling/generate_profile_report.py`. Verified 10/10 SHA-256 hashes in `data/MANIFEST.json`, profiled column types, blank/placeholder counts, exact duplicates vs key collisions, and website-vs-mobile schema mappings (`reports/profiling/*`, `docs/source_data_profile.md`).

---

## 5. Customer and Product Mapping (Member 2)
See [`docs/data_mapping.md`](data_mapping.md).
- **Order IDs:** `WEB-<website_order_id>` (`source_system = 'website'`, 40 retained) and `MOB-<mobile_order_id>` (`source_system = 'mobile'`, 30 retained) = **70 canonical orders**.
- **Customers:** Website IDs map via `customer_identity_crosswalk.csv` (`C026 -> C003`, yielding 25 canonical customers). Mobile numbers strip non-digits to the last 10 digits and match **only** when unique (`+91 98765 10012 -> C012`). Name-only fuzzy merging is strictly forbidden.
- **Products:** Mobile `item_code` maps strictly via `product_id_crosswalk.csv` (`ITEM501 -> PROD101`). Unknown references (`C999`, `9999999999`, `PROD999`, `ITEM999`) are preserved as `NULL` and logged in `integration_exceptions.csv`.

---

## 6. Data Cleaning Methodology (Member 3)
- Exact duplicates (`WEB1005`, `MOB2005`, `PAY0005`) deduplicated; conflicting duplicate keys quarantined rather than guessed.
- Dates standardized from 4 mixed formats (day-first for slash/dash numeric dates) to `YYYY-MM-DD`.
- Mobiles normalized to 10 digits; emails trimmed/lowercased/validated; cities mapped via `city_standardization.csv`.
- Statuses normalized to canonical domain sets (`In Transit -> shipped` for orders, `in_transit` for deliveries; `Canceled -> cancelled`; `SUCCESS -> successful`).
- Invalid numeric values (`WEB1022` `N/A`, `MOB2019` `-50.00`, `PAY0053` `-120.00`, `PROD112` `N/A`) and chronological errors (`DEL0056`) nullified at field level without discarding valid parent/child records.

---

## 7. Data Quality and Quarantine
All 17 source anomalies (3 exact duplicates, 1 approved customer alias merge, 13 nullified fields) are preserved with raw JSON payloads and rejection reasons in [`data/quarantine/rejected_records.csv`](../data/quarantine/rejected_records.csv) and [`reports/data_quality/data_quality_report.md`](../reports/data_quality/data_quality_report.md). Variance across raw = clean + removed/merged is `0` for all datasets.

---

## 8. MySQL Database Structure (`ShopSphere_Ecommerce_DB`)
See [`docs/database_design.md`](database_design.md) and [`sql/schema_contract.sql`](../sql/schema_contract.sql).
- **Host / Port:** `127.0.0.1:3308` (`shopsphere-mysql` Docker MySQL 8.0.46 container, persistent volume `shopsphere_mysql_data`).
- **Six Core Base Tables:** `Customers` (25), `Products` (12), `Orders` (70), `Order_Items` (70), `Payments` (69), `Deliveries` (69) with PKs, 5 FKs (`ON UPDATE CASCADE ON DELETE SET NULL` / `CASCADE`), `uq_orders_source (source_system, source_order_id)`, CHECK constraints, and secondary indexes.
- **BI Reporting Views:** 10 Star Schema views (`vw_bi_dim_*`, `vw_bi_fact_*`) and 17 analytics views (`vw_report_*`) added cleanly without altering the 6 base tables.

---

## 9. ETL and Incremental Loading
`ShopSphere_Staging` hosts `stg_*` tables and `etl_batch_audit`. Python loaders compute a deterministic SHA-256 `record_hash` across all normalized fields per row; `sql/load/load_*.sql` performs `INSERT ... ON DUPLICATE KEY UPDATE` updating target columns **only when `target.record_hash <> staged.record_hash`**. Re-running loads inserts `0` and updates `0` rows (`100%` unchanged).

---

## 10. SQL Analytics (`sql/analytics/`, `reports/business/`)
Covers all 17 required analyses using pre-aggregated order-grain CTEs/views (`vw_bi_order_financials`) preventing fan-out:
- **Total Orders:** `70` (`40` website, `30` mobile)
- **Gross Order Value (all 70 orders):** `₹706,851.00` | **Active Order Value (excl. cancelled/returned):** `₹513,192.00`
- **Order-Linked Net Paid Revenue:** `₹719,763.00` (`₹722,262.00` successful - `₹2,499.00` refunded; plus `₹1,299.00` orphan `PAY9999` = `₹723,561.00` gross successful payments)
- **Top Category:** `Electronics` (`₹400,937.00`, 67 units) | **Top Product:** `Mechanical Keyboard` (`PROD112`, `₹111,972.00`, 28 units, `NULL` stock)
- **Top Customer:** `Aditya Naidu` (`C015`, Visakhapatnam, `₹108,693.00`) | **Repeat Customers (>1 order):** `24` of `25`
- **Low-Stock High-Sales (`stock <= 5` or `NULL`):** `PROD112` (NULL), `PROD111` (3), `PROD102` (4), `PROD107` (5).

---

## 11. Order Reconciliation Engine (`src/reconciliation/`, `sql/reconciliation/`)
All 6 mandatory scenarios execute deterministically with zero hardcoding:
- `ORDER_WITHOUT_PAYMENT`: `2` (`MOB-MOB2006`, `WEB-WEB1010`) — cleanly distinguished from `failed` (`2`), `pending` (`1`), and `refunded` (`1`)
- `PAYMENT_WITHOUT_ORDER`: `1` (`PAY9999`, `WEB9999`, `₹1,299.00`)
- `PAYMENT_AMOUNT_MISMATCH` (`> ₹0.01`): `2` (`WEB-WEB1008` diff `₹500.00`, `MOB-MOB2008` diff `₹200.00`; unknown order amounts excluded)
- `CANCELLED_WITH_SUCCESSFUL_PAYMENT`: `12` (`₹219,574.00` collected on cancelled orders)
- `PAID_WITHOUT_DELIVERY`: `1` (`WEB-WEB1016`, `₹7,998.00`)
- `CANCELLED_ORDER_MARKED_DELIVERED`: `12`
- **Rollup:** `30` total issue instances across `17` distinct affected orders (+ `1` orphan payment).

---

## 12–14. Power BI Data Model, Dashboard Pages & DAX Measures
- **Model Documentation:** [`docs/powerbi_data_model.md`](powerbi_data_model.md) (5 Conformed Dimensions, 5 Fact Tables, role-playing `DimDate`, single-direction `1:*` links).
- **Dashboard Guide:** [`docs/dashboard_guide.md`](dashboard_guide.md) (all 5 enterprise 16:9 pages + Order Drill-Through page, synced slicers, Clear Filters bookmark, Navy/Teal/Green/Amber/Red theme).
- **DAX Definitions & SQL Parity:** [`dashboard/powerbi/DAX_Measures.md`](../dashboard/powerbi/DAX_Measures.md) & [`docs/dax_measures.md`](dax_measures.md) — `23/23` core measures verified against live MySQL (`reports/dashboard/dax_sql_reconciliation.csv`).

---

## 15. Testing Evidence
- `pytest -v`: **25 passed, 0 failed** (covering profiling, integration, cleaning, database FK/CHECK/persistence/hash-upsert, reconciliation unit + SQL parity, business analytics, BI Star Schema parity, PBIP structure, 7 PDF acceptance tests, and 21-step pipeline idempotency).
- `python src/integration/test_member2.py`: **24 PASS, 0 FAIL**.
- `python src/database/validate_database.py`: **38/38 checks PASS**.
- `python src/analytics/validate_bi_model.py`: **10/10 Star Schema views & 23/23 DAX-vs-SQL checks PASS**.

---

## 16. Deployment and Execution Steps
```powershell
# 1. Start MySQL 8.0 container (port 3308)
docker compose up -d

# 2. Configure local environment (never commit .env)
Copy-Item .env.example .env

# 3. Install dependencies and run complete 21-step pipeline
pip install -r requirements.txt
python run_pipeline.py

# 4. Run complete automated verification suite
pytest -v
```

---

## 17. Individual Contribution Reports
- [Member 1 — Source Data Discovery & Profiling](contributions/member1_contribution_report.md)
- [Member 2 — Data Integration](contributions/member2_contribution_report.md)
- [Member 3 — Data Cleaning & Quality](contributions/member3_contribution_report.md)
- [Member 4 — MySQL Database & Core KPIs](contributions/member4_contribution_report.md)
- [Member 5 — Business Analytics, Reconciliation & Power BI](contributions/member5_contribution_report.md)

---

## 18. Limitations and Future Improvements
1. **Power BI MySQL Connector Prerequisite:** Power BI Desktop `2.161.851.0` opens `ShopSphere_Executive_Dashboard.pbip` cleanly, but Oracle **MySQL Connector/NET** is not installed on the current host (and installer requires Administrator rights). Once installed, refreshing Power BI loads all 10 live MySQL Star Schema views directly.
2. **Source Watermark Absence:** Starter CSVs lack `updated_at` timestamps; SHA-256 `record_hash` handles incremental detection reliably today, and future CDC/watermark columns can plug directly into `ShopSphere_Staging`.
3. **Single-Item Order Assumption:** Starter order sources contain 1 item per order (`<order_id>-01`); multi-line JSON/CSV order feeds can expand `Order_Items` cleanly without altering the schema or Star Schema BI model.
