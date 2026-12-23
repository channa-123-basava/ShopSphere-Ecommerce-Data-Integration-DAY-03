<div align="center">

<img src="docs/images/shopsphere_hero_banner.png" alt="ShopSphere Unified E-Commerce Data Integration & BI Platform" width="100%" />

<br />

[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](requirements.txt)
[![MySQL 8.0](https://img.shields.io/badge/MySQL-8.0.46-4479A1?style=for-the-badge&logo=mysql&logoColor=white)](docker-compose.yml)
[![Docker Compose](https://img.shields.io/badge/Docker-Compose%20v2-2496ED?style=for-the-badge&logo=docker&logoColor=white)](docker-compose.yml)
[![Power BI PBIP](https://img.shields.io/badge/Power%20BI-PBIP%20%2F%20TMDL-F2C811?style=for-the-badge&logo=powerbi&logoColor=black)](dashboard/powerbi/ShopSphere_Executive_Dashboard.pbip)
[![Pipeline](https://img.shields.io/badge/Pipeline-21%2F21%20PASS-16A34A?style=for-the-badge)](reports/pipeline_execution_summary.md)
[![Pytest](https://img.shields.io/badge/Pytest-27%2F27%20PASS-0D9488?style=for-the-badge&logo=pytest&logoColor=white)](tests/)
[![DB Checks](https://img.shields.io/badge/DB%20Checks-38%2F38%20PASS-0284C7?style=for-the-badge)](reports/database/database_validation_report.md)
[![DAX Parity](https://img.shields.io/badge/DAX--SQL%20Parity-23%2F23%20PASS-7C3AED?style=for-the-badge)](reports/dashboard/dax_sql_reconciliation.csv)
[![Testing Report](https://img.shields.io/badge/Member%204-Testing%20Report-0F766E?style=for-the-badge)](documentation/member4/TESTING_REPORT.md)

**Day 03 E-Commerce Data Integration Hackathon — Complete End-to-End Platform (Members 1–5)**

[Overview](#executive-overview) • [Architecture](#system-architecture) • [Database & Star Schema](#database-er--power-bi-star-schema) • [Data Quality](#data-quality-cleaning--quarantine) • [Analytics & Reconciliation](#business-intelligence--6-scenario-reconciliation) • [Power BI](#power-bi-executive-dashboard) • [Evidence](#member-4-database-verification--output-evidence) • [Quickstart](#quickstart--single-command-execution) • [Docs](#documentation--team-contributions)

</div>

---

## Executive Overview

**ShopSphere** operates separate **Website** (`website_orders.csv`) and **Mobile App** (`mobile_orders.csv`) order streams alongside disconnected customer, product, payment, and delivery datasets. This platform unifies all six sources into a **validated, idempotent MySQL 8.0 data warehouse** (`ShopSphere_Ecommerce_DB`), executes **16 business analytics SQL views (18 CSV reports)** and a **6-scenario order reconciliation engine (8 CSV reports)**, and delivers a **10-view Star Schema Power BI Executive Dashboard** (`43` DAX measures, `5+1` pages).

### Verified Headline Metrics (Live `127.0.0.1:3308/ShopSphere_Ecommerce_DB`)

| Metric | Verified Value | Details |
|---|---:|---|
| **Total Unified Orders** | `70` | `40` website (`57.1%`) • `30` mobile (`42.9%`) |
| **Gross Order Value** | `₹706,851.00` | All 70 orders (`Order_Items.line_amount`) |
| **Active Order Value** | `₹513,192.00` | Excluding cancelled (`12`) and returned (`9`) orders |
| **Gross Successful Payments** | `₹723,561.00` | Includes orphan `PAY9999` (`₹1,299.00`) |
| **Net Paid Revenue (Order-Linked)** | `₹719,763.00` | `₹722,262.00` successful − `₹2,499.00` refunded |
| **Average Order Value (AOV)** | `₹10,097.87` | Mobile `₹16,870.97` vs Website `₹5,018.05` |
| **Unique / Repeat Customers** | `25` / `24` | `96.0%` repeat rate among known customers (`C026 → C003` merged) |
| **Reconciliation Issues** | `30` instances | Across `17` distinct affected orders (+ `1` orphan payment `PAY9999`) |
| **Warehouse & BI Views** | `6` tables • `26` views | `6` core 3NF tables + `10` Star Schema BI views + `1` financials helper + `15` report views |
| **Automated Verification** | `100%` PASS | `21/21` pipeline • `27/27` pytest • `24/24` M2 • `38/38` DB • `23/23` SQL–DAX |

> [!TIP]
> **Key Engineering Guarantees:** Immutable source verification via SHA-256 (`data/MANIFEST.json`), **zero silent drops** (`17` anomalies preserved with raw JSON payloads in quarantine), **no fuzzy name-only merges**, **idempotent incremental loading** via SHA-256 `record_hash` change detection (`0` inserts / `0` updates on reruns), and **anti-fan-out Star Schema grain isolation**.

---

## System Architecture

![ShopSphere End-to-End 21-Step Data Integration Architecture](docs/architecture_diagram.png)

### Logical Pipeline Flow

```mermaid
flowchart LR
    RAW["data/raw/ (6 CSVs)\ndata/reference/ (4 CSVs)\nSHA-256 MANIFEST"] --> M1["Member 1\nProfiling\nsrc/profiling/"]
    RAW --> M2["Member 2\nIntegration\nWEB- / MOB- IDs"]
    M1 --> M2
    M2 --> M3["Member 3\nCleaning & QA\nZero Silent Drops"]
    M3 --> Q["data/quarantine/\n17 Anomalies\n(Raw JSON)"]
    M3 --> STG["Member 4\nShopSphere_Staging\nSHA-256 record_hash"]
    STG -->|"ON DUPLICATE KEY UPDATE\n(hash diff only)"| CORE["ShopSphere_Ecommerce_DB\n6 Core 3NF Tables\n38/38 Checks PASS"]
    CORE --> ANL["Member 5 Analytics\n16 SQL Views → 18 CSVs\nreports/business/"]
    CORE --> REC["Member 5 Reconciliation\n6 Scenarios → 8 CSVs\nreports/reconciliation/"]
    CORE --> BI["Star Schema BI Views\n5 Dims + 5 Facts\n23/23 SQL-DAX Parity"]
    BI --> PBI["Power BI Project\n.pbip / TMDL / 43 DAX\n5+1 Pages"]
```

### Architectural Layers

| Layer | Owner | Key Modules / Schemas | Primary Artifacts |
|---|---|---|---|
| **1. Source & Contract** | Shared | `data/raw/`, `data/reference/`, `config/project_contract.yaml` | `data/MANIFEST.json` (10 SHA-256 hashes) |
| **2. Discovery & Profiling** | Member 1 | `src/profiling/` (6 scripts) | `reports/profiling/*`, `docs/source_data_profile.md` |
| **3. Integration & Mapping** | Member 2 | `src/integration/` (`WEB-`/`MOB-`, crosswalks) | `data/processed/unified_orders.csv`, `integration_exceptions.csv` |
| **4. Cleaning & Quarantine** | Member 3 | `src/cleaning/` (dedup, ISO dates, standardization) | `data/cleaned/*_clean.csv`, `data/quarantine/rejected_records.csv` |
| **5. Warehouse & ETL** | Member 4 | `src/database/`, `sql/schema/`, `sql/load/` | `ShopSphere_Staging` + `ShopSphere_Ecommerce_DB` (`127.0.0.1:3308`) |
| **6. Analytics, Recon & BI** | Member 5 | `src/analytics/`, `src/reconciliation/`, `sql/bi/`, `dashboard/powerbi/` | 18 business CSVs, 8 recon CSVs, `.pbip` Executive Dashboard |

---

## Database ER & Power BI Star Schema

![ShopSphere Database ER Schema & Power BI Anti-Fan-Out Star Schema](docs/images/er_and_star_schema.png)

### Core MySQL 8.0 Relational Tables (`ShopSphere_Ecommerce_DB`)

```mermaid
erDiagram
    Customers ||--o{ Orders : "customer_id (nullable FK)"
    Orders ||--|{ Order_Items : "order_id (ON DELETE CASCADE)"
    Products ||--o{ Order_Items : "product_id (nullable FK)"
    Orders ||--o{ Payments : "order_id (nullable FK for orphans)"
    Orders ||--o{ Deliveries : "order_id (nullable FK for orphans)"
```

| Table | Loaded Rows | Source File | Integrity & Key Design Rules |
|---|---:|---|---|
| `Customers` | `25` | `data/cleaned/customers_clean.csv` | `C026` merged into `C003` via crosswalk; `C012.email` & `C020.city` preserved as `NULL` |
| `Products` | `12` | `data/cleaned/products_clean.csv` | `PROD112` invalid stock (`N/A`) retained as `NULL`; `CHECK (unit_price >= 0, stock_quantity >= 0)` |
| `Orders` | `70` | `data/cleaned/orders_clean.csv` | `40` `website` + `30` `mobile`; `UQ(source_system, source_order_id)`; `total_amount` from items |
| `Order_Items` | `70` | `data/cleaned/order_items_clean.csv` | `<order_id>-01`; `line_amount = quantity * unit_price`; invalid prices retained as `NULL` |
| `Payments` | `69` | `data/cleaned/payments_clean.csv` | `PAY0005` dup removed; `PAY0053` negative → `NULL`; `PAY9999` orphan → `NULL` FK |
| `Deliveries` | `69` | `data/cleaned/deliveries_clean.csv` | `DEL0056` bad chronology → `NULL` `delivery_date`; `DEL9999` orphan → `NULL` FK |

Every base table stores a deterministic **`record_hash CHAR(64)`**, `created_at`, and `updated_at`. During ETL, `ShopSphere_Staging` (`stg_*` + `etl_batch_audit`) runs `INSERT ... ON DUPLICATE KEY UPDATE` updating target columns **only when `target.record_hash <> staged.record_hash`**, guaranteeing true idempotency across reruns.

### Power BI Anti-Fan-Out Star Schema (`sql/bi/star_schema_views.sql`)

To eliminate row multiplication across items, payments, and deliveries, the BI layer exposes **10 reporting views** over the untouched 6 base tables with **23 single-direction `1:*` relationships** and **zero fact-to-fact joins**:

- **5 Conformed Dimensions:** `DimDate` (`105` days, `2026-01-05` → `2026-04-19`), `DimCustomer` (`26`, incl. `UNKNOWN`), `DimProduct` (`13`, incl. `UNKNOWN` + `stock_risk`), `DimSource` (`3`), `DimOrderStatus` (`9`).
- **5 Grain-Isolated Facts:** `FactOrders` (`70`, 1/order), `FactOrderItems` (`70`, 1/line), `FactPayments` (`69`, 1/payment), `FactDeliveries` (`69`, 1/delivery), `FactReconciliation` (`30`, 1/issue).
- **Role-Playing `DimDate`:** Active relationship on `order_date_key` across all facts; inactive relationships on `FactPayments[payment_date_key]` and `FactDeliveries[delivery_date_key]` activated via `USERELATIONSHIP(...)`.
- **Central Measures Table (`_Measures`):** `43` formatted DAX measures in INR (`₹`) — full source in [`dashboard/powerbi/DAX_Measures.md`](dashboard/powerbi/DAX_Measures.md).

---

## Data Quality, Cleaning & Quarantine

![ShopSphere Data Quality, Cleaning & Quarantine Pipeline](docs/images/data_lineage_quality.png)

### Raw → Cleaned → Quarantine Reconciliation (`Variance = 0`)

| Dataset | Raw Rows | Clean Rows | Removed / Merged | Nullified Field Rejects | Quarantine Entries | Variance |
|---|---:|---:|---:|---:|---:|---:|
| `customers` | `26` | `25` | `1` (`C026 → C003`) | `2` | `3` | `0` |
| `products` | `12` | `12` | `0` | `1` (`PROD112` stock) | `1` | `0` |
| `orders (website + mobile)` | `72` | `70` | `2` (`WEB1005`, `MOB2005`) | `6` | `8` | `0` |
| `order_items` | `70` | `70` | `0` | `0` | `0` | `0` |
| `payments` | `70` | `69` | `1` (`PAY0005`) | `2` | `3` | `0` |
| `deliveries` | `69` | `69` | `0` | `2` | `2` | `0` |
| **Total** | **`319`** | **`315`** | **`4`** | **`13`** | **`17`** | **`0`** |

<details>
<summary><b>View Detailed Standardization & Quarantine Rules</b></summary>

- **Canonical Order IDs:** `WEB-<website_order_id>` and `MOB-<mobile_order_id>` preserve complete source lineage (`source_system`, `source_order_id`).
- **Customer & Product Crosswalks:** `C026 → C003` via `customer_identity_crosswalk.csv`; mobile numbers stripped to last 10 digits and matched **only** when unique (`+91 98765 10012 → C012`); `ITEM501..512 → PROD101..112` via `product_id_crosswalk.csv`. Unmatched references (`C999`, `9999999999`, `PROD999`, `ITEM999`) are preserved as `NULL`.
- **Format Normalization:** 4 mixed date formats converted to ISO `YYYY-MM-DD`; mobiles normalized to 10 digits; emails trimmed/lowercased; cities mapped via `city_standardization.csv`; order/payment/delivery statuses mapped to canonical domain sets (`In Transit → shipped` / `in_transit`, `Canceled → cancelled`, `SUCCESS → successful`).
- **Quarantine Preservation:** All 17 source anomalies (3 exact duplicates, 1 approved customer alias, 2 invalid unit prices, 1 negative payment `PAY0053`, 1 invalid stock `PROD112`, 1 delivery chronology error `DEL0056`, 2 orphan references `PAY9999`/`DEL9999`, 4 unmatched FKs, 2 missing fields) remain inspectable with raw JSON payloads in [`data/quarantine/rejected_records.csv`](data/quarantine/rejected_records.csv).

</details>

---

## Business Intelligence & 6-Scenario Reconciliation

![ShopSphere Verified Business Intelligence & 6-Scenario Reconciliation Snapshot](docs/images/analytics_reconciliation_overview.png)

### Channel, Monthly & Payment Performance Highlights

| Channel (`source_system`) | Orders | Delivered / Cancelled / Returned | Units | Gross Order Value | Active Order Value | Net Paid Revenue | AOV |
|---|---:|---|---:|---:|---:|---:|---:|
| **Mobile** | `30` | `4` / `4` / `4` | `75` | `₹506,129.00` | `₹381,245.00` | `₹536,536.00` | `₹16,870.97` |
| **Website** | `40` | `7` / `8` / `5` | `80` | `₹200,722.00` | `₹131,947.00` | `₹183,227.00` | `₹5,018.05` |

| Payment Method | Transactions | Success / Failed / Pending / Refunded | Successful Amount (INR) | Success Rate |
|---|---:|---|---:|---:|
| **UPI** | `14` | `14` / `0` / `0` / `0` | `₹259,268.00` | `100.00%` |
| **Card** | `14` | `14` / `0` / `0` / `0` | `₹68,473.00` | `100.00%` |
| **Net Banking** | `14` | `13` / `1` / `0` / `0` | `₹250,969.00` | `92.86%` |
| **COD** | `13` | `12` / `0` / `1` / `0` | `₹78,876.00` | `92.31%` |
| **Wallet** | `14` | `12` / `1` / `0` / `1` | `₹65,975.00` | `85.71%` |

> [!WARNING]
> **Low-Stock, High-Sales Alert (`stock_quantity <= 5` or `NULL`):**
> `PROD112` (**Mechanical Keyboard**, Electronics, `NULL` stock — `28` units sold, `₹111,972.00`, **`CRITICAL_UNKNOWN_STOCK`**) • `PROD102` (**WorkPro Laptop**, `4` in stock, `₹58,999.00`) • `PROD111` (**ViewPlus Monitor**, `3` in stock, `₹51,996.00`) • `PROD107` (**Runner Sports Shoes**, `5` in stock, `₹20,994.00`).

### 6-Scenario Order Reconciliation Matrix

> Total: **`30` issue instances** across **`17` distinct affected orders** *(+ `1` orphan payment `PAY9999`)*. Cancelled orders appear in both Scenarios 4 & 6; issues are never blindly summed as unique orders.

| # | Issue Type | Severity | Count | Key Affected Records / Exposure | Output CSV |
|---|---|---|---:|---|---|
| 1 | `ORDER_WITHOUT_PAYMENT` | `HIGH` | `2` | `MOB-MOB2006`, `WEB-WEB1010` (`₹7,395.00` unpaid) | [`missing_payments.csv`](reports/reconciliation/missing_payments.csv) |
| 2 | `PAYMENT_WITHOUT_ORDER` | `CRITICAL` | `1` | `PAY9999` (`WEB9999`, `₹1,299.00` orphan) | [`orphan_payments.csv`](reports/reconciliation/orphan_payments.csv) |
| 3 | `PAYMENT_AMOUNT_MISMATCH` | `HIGH` | `2` | `WEB-WEB1008` (`₹500.00`), `MOB-MOB2008` (`₹200.00`) | [`payment_mismatches.csv`](reports/reconciliation/payment_mismatches.csv) |
| 4 | `CANCELLED_WITH_SUCCESSFUL_PAYMENT` | `CRITICAL` | `12` | `₹219,574.00` collected on cancelled orders | [`cancelled_successful_payments.csv`](reports/reconciliation/cancelled_successful_payments.csv) |
| 5 | `PAID_WITHOUT_DELIVERY` | `HIGH` | `1` | `WEB-WEB1016` (`₹7,998.00` paid, no shipment) | [`paid_without_delivery.csv`](reports/reconciliation/paid_without_delivery.csv) |
| 6 | `CANCELLED_ORDER_MARKED_DELIVERED` | `CRITICAL` | `12` | Same 12 cancelled orders marked `delivered` | [`cancelled_delivered.csv`](reports/reconciliation/cancelled_delivered.csv) |

**Scenario 1 Payment Coverage Safeguard:** Only orders with **no payment record** (`2`) are flagged as `ORDER_WITHOUT_PAYMENT`. Orders with `failed` (`2`), `pending` (`1`), `refunded` (`1`), or `successful` (`64`) payment rows are explicitly distinguished in [`reports/reconciliation/reconciliation_summary.csv`](reports/reconciliation/reconciliation_summary.csv).

---

## Power BI Executive Dashboard

![Power BI Executive Dashboard — 5+1 Page Architecture Blueprint](docs/images/powerbi_dashboard_blueprint.png)

**Project File:** [`dashboard/powerbi/ShopSphere_Executive_Dashboard.pbip`](dashboard/powerbi/ShopSphere_Executive_Dashboard.pbip) (Maintainable `.pbip` + TMDL Semantic Model + PBIR Report + Custom Theme)

| Page | Tab Name | Focus Area & Key Visuals |
|---|---|---|
| **1** | `1. Executive Overview` | 6 KPI cards, Monthly Revenue Trend (Gross vs Net Paid), Web vs Mobile, Status Donut, Category & City bars, Recent Recon Alerts |
| **2** | `2. Sales & Product Analytics` | Gross vs Active Trend, Category Sales, Top 10 Products, Units vs Revenue Scatter, Source by Month, Low-Stock Risk Monitor |
| **3** | `3. Customer & Geo Analytics` | Retention KPIs, Top 10 Customers, City Sales, New vs Repeat Donut, Purchase Frequency, Customer Detail table |
| **4** | `4. Payment & Delivery` | Local Payment/Delivery/Method slicers, Status Donuts, Method Performance, Delivered vs Returned, Order × Payment Matrix |
| **5** | `5. Reconciliation Control` | 6-scenario KPI strip, Issues by Type/Month, Expected vs Paid, Diff Distribution, Conditional-Formatted Control Table (`CRITICAL`/`HIGH`) |
| **6** | `Order Drill-Through` | Right-click any `Order ID` on Pages 1–5 to inspect single-order Financials, Line Items, Payments, Delivery & Exceptions |

- **Global Synced Slicers (All 5 Pages):** `Order Date`, `Source System`, `City`, `Product Category`, `Order Status` + **Clear Filters** bookmark button.
- **Enterprise Color Palette (`ShopSphere_Enterprise_Theme.json`):** Navy `#0B1F3A` • Teal `#0D9488` • Success `#16A34A` • Amber `#D97706` • Critical `#DC2626` • Canvas `#F4F6FA`.

<details>
<summary><b>View Authentic Power BI Desktop & Live MySQL Verification Screenshots</b></summary>

<br />

**Power BI Desktop (`.pbip` loaded cleanly with all 10 Star Schema views, `_Measures`, and 5+1 pages):**

![Power BI Desktop PBIP Open](docs/screenshots/member5/powerbi_pbip_open.png)

> [!NOTE]
> **Why cards show `(Blank)` in this screenshot:** Oracle **MySQL Connector/NET** is not currently installed on the build host (installation requires Windows Administrator rights). Once installed, enter your `.env` `DB_USER` and `DB_PASSWORD` in Power BI Desktop's credential prompt and click **Refresh** to populate all 10 live views from `127.0.0.1:3308`. Automated live MySQL parity is continuously verified (`23/23 PASS`) in [`reports/dashboard/dax_sql_reconciliation.csv`](reports/dashboard/dax_sql_reconciliation.csv) and [`docs/screenshots/member5/live_mysql_analytics_summary.png`](docs/screenshots/member5/live_mysql_analytics_summary.png).

**Additional Member 2 Execution Evidence:** [`01_github_branch_setup.png`](docs/screenshots/member2/01_github_branch_setup.png) • [`02_starter_data_verification.png`](docs/screenshots/member2/02_starter_data_verification.png) • [`03_integration_and_quality_results.png`](docs/screenshots/member2/03_integration_and_quality_results.png) • [`04_acceptance_tests.png`](docs/screenshots/member2/04_acceptance_tests.png) • [`05_processed_datasets.png`](docs/screenshots/member2/05_processed_datasets.png)

</details>

---

## Member 4 Database Verification & Output Evidence

All live MySQL `8.0.46` database verification captures (`127.0.0.1:3308`) and automated test outputs are archived in [`documentation/member4/`](documentation/member4/):

- **Word Implementation Report:** [`ShopSphere_Member4_SQL_Database_Documentation.docx`](documentation/member4/ShopSphere_Member4_SQL_Database_Documentation.docx)
- **PDF Implementation Report:** [`ShopSphere_Member4_SQL_Database_siddiq_report.pdf`](documentation/member4/ShopSphere_Member4_SQL_Database_siddiq_report.pdf)
- **Testing Report & Full Evidence Index:** [`TESTING_REPORT.md`](documentation/member4/TESTING_REPORT.md) (`38/38` DB checks PASS • `12/12` `pytest` DB & acceptance tests PASS in `4.80s` • captured `2026-12-23 11:57:18 UTC`)

<details>
<summary><b>View All 7 Live Member 4 Output Screenshots (Docker, Schema, FKs, Counts, 38 Checks, Pytest & EER Diagram)</b></summary>

<br />

| # | Evidence Screenshot | Verified Scope |
|---:|---|---|
| **01** | [`01_docker_mysql_status.png`](documentation/member4/output_screenshots/01_docker_mysql_status.png) | `docker ps`, `docker inspect shopsphere-mysql` (`healthy`), MySQL `8.0.46`, `ShopSphere_Staging` (`7` tables) |
| **02** | [`02_schema_tables_and_views.png`](documentation/member4/output_screenshots/02_schema_tables_and_views.png) | `SHOW FULL TABLES` (`32` objects: `6` core base tables + `11` `vw_bi_*` + `15` `vw_report_*` views) |
| **03** | [`03_foreign_keys_and_indexes.png`](documentation/member4/output_screenshots/03_foreign_keys_and_indexes.png) | `6` PKs, `1` composite UNIQUE, `5` FKs, `11` CHECKs, `27` indexes, `0` FK / duplicate violations |
| **04** | [`04_record_counts_and_amounts.png`](documentation/member4/output_screenshots/04_record_counts_and_amounts.png) | Row counts (`25/12/70/70/69/69`), source split (`40/30`), amount checks, `etl_batch_audit` idempotency |
| **05** | [`05_database_validation_38_checks.png`](documentation/member4/output_screenshots/05_database_validation_38_checks.png) | Complete `38/38 PASS` database validation checklist |
| **06** | [`06_pytest_member4_and_acceptance.png`](documentation/member4/output_screenshots/06_pytest_member4_and_acceptance.png) | Live `pytest tests/test_database.py tests/test_acceptance.py -v` (`12 passed in 4.80s`) |
| **07** | [`07_eer_schema_diagram.png`](documentation/member4/output_screenshots/07_eer_schema_diagram.png) | Reverse-engineered EER schema diagram from live `INFORMATION_SCHEMA` metadata |

![ShopSphere Reverse-Engineered EER Diagram](documentation/member4/output_screenshots/07_eer_schema_diagram.png)

![ShopSphere Live Pytest Member 4 and Acceptance Results](documentation/member4/output_screenshots/06_pytest_member4_and_acceptance.png)

</details>

---

## Verified Local Environment & MySQL Port Configuration

- **Database Engine:** MySQL `8.0.46` (`mysql:8.0` Docker container `shopsphere-mysql`)
- **Host Port Mapping:** `127.0.0.1:3308` → container `3306`
  - *Why port `3308`?* Host port `3306` is occupied by the local Windows `MySQL80` service, and host port `3307` is occupied by `banking_transaction_mysql`. Port `3308` is verified free and clear of Windows TCP exclusions.
- **Persistent Volume:** `shopsphere_mysql_data` → `/var/lib/mysql` (survives container restarts)
- **Schemas:** `ShopSphere_Ecommerce_DB` (6 core tables + 26 reporting/BI views) & `ShopSphere_Staging` (`stg_*` tables + `etl_batch_audit`)

---

## Quickstart & Single-Command Execution

### 1. Prerequisites
- **Python** `3.12` (or `3.11+`)
- **Docker Desktop / Engine** with Docker Compose v2+
- **Power BI Desktop** (`2.161.851.0` verified; **MySQL Connector/NET** required on Windows host for live MySQL refresh inside Power BI Desktop)

### 2. Clone, Configure Environment & Dependencies
```powershell
git clone https://github.com/channa-123-basava/ShopSphere-Ecommerce-Data-Integration-DAY-03.git
cd ShopSphere-Ecommerce-Data-Integration-DAY-03

pip install -r requirements.txt
Copy-Item .env.example .env
# Edit .env with your local database credentials (MYSQL_HOST_PORT=3308)
```

### 3. Start MySQL 8.0 Container
```powershell
docker compose up -d
```

### 4. Execute the Complete 21-Step End-to-End Pipeline
```powershell
python run_pipeline.py
```

<details>
<summary><b>View All 21 Pipeline Stages (Latest Run: 21/21 PASS in ~3.5s)</b></summary>

| Step | Stage | Step | Stage |
|---:|---|---:|---|
| **01** | Verify raw datasets & `MANIFEST.json` SHA-256 | **12** | Load `Orders` idempotently (70) |
| **02** | Execute Member 1 source data profiling | **13** | Load `Order_Items` idempotently (70) |
| **03** | Execute Member 2 customer mapping | **14** | Load `Payments` idempotently (69) |
| **04** | Execute Member 2 product mapping | **15** | Load `Deliveries` idempotently (69) |
| **05** | Integrate website & mobile orders (70) | **16** | Run 38 DB validation checks & 16 core KPIs |
| **06** | Clean & transform all 6 datasets | **17** | Execute 16 analytics views & export 18 CSVs |
| **07** | Generate & verify data quality reports | **18** | Run 6-scenario reconciliation engine |
| **08** | Start / check MySQL 8.0 on port `3308` | **19** | Verify generated business & recon CSVs |
| **09** | Create / validate `ShopSphere_Ecommerce_DB` | **20** | Generate `pipeline_execution_summary.md` |
| **10** | Load `Customers` idempotently (25) | **21** | Validate 10 Star Schema views & 23 DAX–SQL parity |
| **11** | Load `Products` idempotently (12) | | |

Full latest execution log: [`reports/pipeline_execution_summary.md`](reports/pipeline_execution_summary.md)

</details>

---

## Automated Verification & Test Suite

```powershell
# Complete pytest suite (8 test files, 27 test functions)
pytest -v

# Starter dataset SHA-256 integrity check
python scripts/verify_starter_data.py

# Member 2 standalone acceptance suite (24/24 PASS)
python src/integration/test_member2.py

# Run individual stage modules
python src/profiling/generate_profile_report.py
python src/integration/integrate_orders.py
python src/cleaning/generate_data_quality_report.py
python src/database/load_all_data.py
python src/database/validate_database.py
python src/analytics/run_reports.py
python src/reconciliation/reconcile_orders.py
python src/analytics/validate_bi_model.py
```

| Verification Suite | Scope | Verified Result |
|---|---|---:|
| `pytest -v` (`tests/`) | Profiling, integration, cleaning, DB constraints/persistence/hash-upsert, reconciliation, analytics/BI, 7 acceptance tests, pipeline | **`27 / 27 PASS`** |
| `src/integration/test_member2.py` | Order IDs, customer/product crosswalks, null preservation, duplicates | **`24 / 24 PASS`** |
| `src/database/validate_database.py` | Schema, PK/FK/UQ/CHECK, row counts, formulas, orphan preservation, 16 KPIs | **`38 / 38 PASS`** |
| `src/analytics/validate_bi_model.py` | 10 Star Schema views & live MySQL vs DAX formula reconciliation | **`23 / 23 PASS`** |
| `scripts/verify_starter_data.py` | Raw & reference CSV row counts & SHA-256 checksums | **`10 / 10 PASS`** |

<details>
<summary><b>Troubleshooting & Common Setup Notes</b></summary>

- **Port `3308` vs `3306` / `3307`:** Ensure `.env` sets `MYSQL_HOST_PORT=3308` so `shopsphere-mysql` does not collide with local Windows `MySQL80` (`3306`) or other containers (`3307`).
- **`Database credentials not found`:** Copy `.env.example` to `.env` and populate `DB_PASSWORD` / `MYSQL_ROOT_PASSWORD` (never commit `.env`).
- **`mysql` command not recognized in PowerShell:** Use **MySQL Workbench** connected to `127.0.0.1:3308`, or execute SQL inside the container via `docker exec -i shopsphere-mysql mysql -u root -p`.
- **Power BI shows `(Blank)` visuals:** Install Oracle **MySQL Connector/NET** (requires Windows Administrator rights), enter `.env` credentials in Power BI Desktop, and click **Refresh**.
- **Windows NTFS case sensitivity:** Canonical pipeline assets live under lowercase `data/`, `reports/`, and `sql/`. Supplemental team submission folders (`Data/`, `Reports/`, `SQL/`, `Python/`) are tracked separately in Git — keep commits scoped to avoid accidental case collisions on Windows.

</details>

---

## Repository Structure

```text
├── config/                    # Shared contract (project_contract.yaml)
├── dashboard/
│   └── powerbi/               # Power BI Project (.pbip, TMDL SemanticModel, 5+1 page Report, DAX, M, Theme)
├── data/
│   ├── raw/                   # Immutable source CSVs (website, mobile, customers, products, payments, deliveries)
│   ├── reference/             # Crosswalks (product_id, customer_identity, city_standardization, known_test_scenarios)
│   ├── processed/             # Member 2 unified_orders.csv, mapping outputs & integration exceptions
│   ├── cleaned/               # Member 3 cleaned CSVs aligned 1:1 to MySQL tables
│   ├── quarantine/            # Rejected rows, duplicates, aliases & raw JSON payload audits (17 anomalies)
│   └── MANIFEST.json          # SHA-256 checksums & expected row counts for starter data
├── docs/
│   ├── images/                # High-DPI README visuals (hero banner, ER/Star Schema, DQ funnel, BI/Recon, PBI blueprint)
│   ├── architecture_diagram.png # End-to-end 21-step system architecture diagram
│   ├── architecture.md        # System architecture, lineage & ER overview
│   ├── data_mapping.md        # Website/Mobile integration specification
│   ├── database_design.md     # MySQL 8.0 schema, indexes, constraints & hash-upsert design
│   ├── source_data_profile.md # Member 1 profiling report
│   ├── dashboard_guide.md     # Power BI 5+1 page usage, connector setup & refresh guide
│   ├── powerbi_data_model.md  # Star Schema dimensions, facts, role-playing dates & anti-fan-out rules
│   ├── dax_measures.md        # DAX measures summary & live SQL parity matrix
│   ├── final_project_documentation.md # Complete 18-section client handover documentation
│   ├── screenshots/           # Authentic Member 2 & Member 5 execution screenshots
│   └── contributions/         # Individual contribution reports (Members 1–5)
├── documentation/
│   └── member4/               # Member 4 .docx/.pdf reports, TESTING_REPORT.md & 7 live output screenshots
├── img/                       # Supplemental architecture diagram visual
├── logs/                      # Pipeline execution logs (pipeline_run.log)
├── reports/
│   ├── final_audit_report.md  # Pre-development Git, code & live DB audit
│   ├── pipeline_execution_summary.md # Latest 21-step execution summary
│   ├── profiling/             # Member 1 CSV, TXT, Excel/HTML & Markdown profiling reports (16 files)
│   ├── data_quality/          # Member 3 cleaning summary, rejected records & quality report
│   ├── database/              # Member 4 load audit, 38-check validation & 16 KPI query outputs
│   ├── business/              # Member 5 business intelligence CSV reports (18 files) + summary
│   ├── reconciliation/        # Member 5 reconciliation summary, details & 6 scenario CSVs (8 CSVs + MD)
│   └── dashboard/             # 10 Star Schema view CSV exports & 23-row DAX–SQL parity audit
├── scripts/                   # verify_starter_data.py
├── sql/                       # 19 canonical SQL scripts (schema_contract, schema/, load/, validation/, analytics/, reconciliation/, bi/)
├── src/                       # Modular Python packages (profiling, integration, cleaning, database, analytics, reconciliation)
├── tests/                     # 8 pytest modules (27 test functions)
├── Data/, Python/, Reports/, SQL/ # Supplemental SQL & reconciliation team submission folders (3 SQL files, 6 Python loaders, PDF reports)
├── Yedoti Premchand_Contribution Report.pdf # Supplemental individual PDF contribution report
├── .env.example               # Environment configuration template (MYSQL_HOST_PORT=3308)
├── docker-compose.yml         # MySQL 8.0 container with persistent volume & 127.0.0.1:3308 binding
├── requirements.txt           # Python dependencies
└── run_pipeline.py            # Single-command 21-step end-to-end orchestrator
```

---

## Documentation & Team Contributions

### Technical Documentation Index
- [Architecture Overview](docs/architecture.md) • [Source Data Profile](docs/source_data_profile.md) • [Data Mapping Spec](docs/data_mapping.md)
- [MySQL 8.0 Database Design](docs/database_design.md) • [Member 4 Testing Report](documentation/member4/TESTING_REPORT.md) • [Power BI Star Schema Model](docs/powerbi_data_model.md) • [Power BI Dashboard Guide](docs/dashboard_guide.md)
- [DAX Measures Reference](dashboard/powerbi/DAX_Measures.md) • [DAX–SQL Parity Summary](docs/dax_measures.md) • [Final Client Handover (18 Sections)](docs/final_project_documentation.md)
- [Pre-Development Audit Report](reports/final_audit_report.md) • [Business Analytics Report](reports/business/business_analytics_report.md) • [Order Reconciliation Report](reports/reconciliation/reconciliation_report.md)

### Individual Member Contribution Reports
| Member | Contributor | Role & Ownership | Contribution Report & Evidence |
|---|---|---|---|
| **Member 1** | Channabasava | Source Data Discovery & Profiling | [member1_contribution_report.md](docs/contributions/member1_contribution_report.md) • [Handover](reports/profiling/Member_1_Handover.md) • [Testing](reports/profiling/Testing_and_Errors.md) |
| **Member 2** | Nimmanapalli Ukesh Reddy | Cross-Channel Order Integration & Mapping | [member2_contribution_report.md](docs/contributions/member2_contribution_report.md) • [Mapping Spec](docs/data_mapping.md) |
| **Member 3** | Member 3 | Data Cleaning, Standardization & Quarantine | [member3_contribution_report.md](docs/contributions/member3_contribution_report.md) • [DQ Report](reports/data_quality/data_quality_report.md) |
| **Member 4** | Mohammad Siddiq Shaik | MySQL 8.0 Warehouse, Hash-Upsert ETL, Core KPIs & GitHub Coord. | [member4_contribution_report.md](docs/contributions/member4_contribution_report.md) • [DOCX](documentation/member4/ShopSphere_Member4_SQL_Database_Documentation.docx) • [PDF](documentation/member4/ShopSphere_Member4_SQL_Database_siddiq_report.pdf) • [Testing Report](documentation/member4/TESTING_REPORT.md) |
| **Member 5** | Member 5 | Business Analytics, Reconciliation Engine & Power BI | [member5_contribution_report.md](docs/contributions/member5_contribution_report.md) • [Dashboard Guide](docs/dashboard_guide.md) |
| **SQL & Recon** | Yedoti Premchand | Supplemental SQL Setup, Analysis & Reconciliation PDFs | [Contribution PDF](Yedoti%20Premchand_Contribution%20Report.pdf) • [Business PDF](Reports/ShopSphere_Business_Analysis_Report.pdf) • [Reconciliation PDF](Reports/ShopSphere_SQL_Reconciliation_Report.pdf) |

---

## Known Limitations & Production Roadmap

1. **Power BI Live MySQL Connector Prerequisite:** Installing Oracle **MySQL Connector/NET** (Administrator privileges) is required on Windows hosts for live Power BI Desktop refresh from `127.0.0.1:3308`.
2. **Source Watermark / CDC:** Starter CSVs lack `updated_at` timestamps; deterministic SHA-256 `record_hash` detection handles incremental loads today, and future CDC/watermark feeds can plug directly into `ShopSphere_Staging`.
3. **Multi-Line Orders:** Current sources contain 1 item per order (`<order_id>-01`). Multi-line order payloads can expand `Order_Items` seamlessly with zero schema or Star Schema redesign.
4. **CI/CD Automation:** Containerized GitHub Actions running `verify_starter_data.py`, `run_pipeline.py`, and `pytest -v` against a MySQL 8.0 service container can automate end-to-end PR verification.

---

<div align="center">

Built for the **ShopSphere Day 03 E-Commerce Data Integration Hackathon** • Verified on `MySQL 8.0.46` • Zero Silent Drops • `100%` SQL–DAX Parity

</div>
