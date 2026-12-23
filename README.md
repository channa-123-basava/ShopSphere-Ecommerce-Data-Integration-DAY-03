# ShopSphere Unified E-Commerce Data Integration Platform

**Day 03 E-Commerce Data Integration Hackathon — Complete End-to-End Implementation (Members 1–5)**

ShopSphere integrates separate Website and Mobile Application order streams with customer, product, payment, and delivery datasets into a validated, idempotent MySQL 8.0 data warehouse (`ShopSphere_Ecommerce_DB`), runs a 6-scenario order reconciliation engine, exports 18 business intelligence CSV reports, and provides a 10-view Star Schema Power BI project (`dashboard/powerbi/ShopSphere_Executive_Dashboard.pbip`).

---

## Verified Local Environment & MySQL Port Configuration
- **Database Engine:** MySQL 8.0.46 (`mysql:8.0` Docker container `shopsphere-mysql`)
- **Verified Free Host Port:** `3308` (`127.0.0.1:3308` -> container `3306`)
  - *Why not 3306 or 3307?* Host port `3306` is occupied by the local Windows `MySQL80` service, and host port `3307` is occupied by the existing `banking_transaction_mysql` container. Port `3308` was verified free and clear of Windows TCP exclusions.
- **Persistent Volume:** `shopsphere_mysql_data` mapped to `/var/lib/mysql` (persists across container restarts).
- **Databases:** `ShopSphere_Ecommerce_DB` (6 core relational base tables + Star Schema BI & analytics reporting views) and `ShopSphere_Staging` (`stg_*` staging tables + `etl_batch_audit`).

---

## Quickstart & Single-Command Execution

### 1. Prerequisites
- Python 3.12 (or 3.11+)
- Docker Desktop / Docker Engine with Docker Compose v2+
- Power BI Desktop (`2.161.851.0` installed; **MySQL Connector/NET** required on host for live MySQL refresh inside Power BI Desktop)

### 2. Setup Environment & Dependencies
```powershell
pip install -r requirements.txt
Copy-Item .env.example .env
# Edit .env with your local database credentials (MYSQL_HOST_PORT=3308)
```

### 3. Start MySQL 8.0 Container
```powershell
docker compose up -d
```

### 4. Run the Complete End-to-End Pipeline (Steps 1–21)
```powershell
python run_pipeline.py
```
`run_pipeline.py` runs all 21 stages sequentially and fails fast on critical errors:
1–7. Verify raw & reference SHA-256 checksums (`data/MANIFEST.json`), execute Member 1 profiling, run Member 2 customer/product mapping & Website/Mobile order integration, execute Member 3 cleaning & quarantine, and verify data quality reports.  
8–16. Verify/start MySQL 8.0 on port `3308`, create/validate schemas/indexes/constraints, load all six core tables parent-before-child via SHA-256 `record_hash` idempotent staging upserts, and run 38 database integrity checks + 16 core KPI SQL queries.  
17–21. Execute Member 5 business analytics (18 CSV reports in `reports/business/`), run the 6-scenario reconciliation engine (8 CSV reports in `reports/reconciliation/`), verify all outputs, generate `reports/pipeline_execution_summary.md`, and validate all 10 Power BI Star Schema views & 23 SQL-vs-DAX parity checks (`reports/dashboard/`).

---

## Automated Verification & Test Commands
```powershell
# Verify raw & reference starter datasets against MANIFEST.json
python scripts/verify_starter_data.py

# Run complete unit, integration, cleaning, database, reconciliation, analytics, BI, acceptance, and pipeline tests
pytest -v

# Run Member 2 standalone acceptance suite
python src/integration/test_member2.py

# Run individual stage scripts
python src/profiling/generate_profile_report.py
python src/integration/integrate_orders.py
python src/cleaning/generate_data_quality_report.py
python src/database/load_all_data.py
python src/database/validate_database.py
python src/analytics/run_reports.py
python src/reconciliation/reconcile_orders.py
python src/analytics/validate_bi_model.py
```

---

## Repository Structure
```text
├── config/                    # Shared contract (project_contract.yaml)
├── dashboard/
│   └── powerbi/               # Maintainable Power BI Project (.pbip, TMDL SemanticModel, 5+1 page Report, DAX, M, Theme)
├── data/
│   ├── raw/                   # Immutable source CSVs (website, mobile, customers, products, payments, deliveries)
│   ├── reference/             # Crosswalks (product_id, customer_identity, city_standardization, known_test_scenarios)
│   ├── processed/             # Member 2 unified_orders.csv, mapping outputs, and integration exceptions
│   ├── cleaned/               # Member 3 cleaned CSVs aligned 1:1 to MySQL tables
│   └── quarantine/            # Rejected rows, duplicates, aliases, and field-level nullification audits
├── docs/
│   ├── architecture.md        # System architecture, lineage & ER diagram (+ architecture_diagram.png)
│   ├── data_mapping.md        # Website/Mobile integration specification
│   ├── database_design.md     # MySQL 8.0 schema, indexes, constraints & hash-upsert design
│   ├── source_data_profile.md # Member 1 profiling report
│   ├── dashboard_guide.md     # Power BI 5-page dashboard usage, connector setup & refresh guide
│   ├── powerbi_data_model.md  # Star Schema dimensions, facts, role-playing dates & anti-fan-out design
│   ├── dax_measures.md        # DAX measures summary & live SQL parity matrix
│   ├── final_project_documentation.md # Complete 18-section client handover documentation
│   ├── screenshots/           # Member 2 & Member 5 authentic execution evidence
│   └── contributions/         # Individual contribution reports for Members 1–5
├── logs/                      # Pipeline execution logs (pipeline_run.log)
├── reports/
│   ├── final_audit_report.md  # Pre-development Git, code & live DB audit
│   ├── profiling/             # Member 1 CSV & TXT profiling reports
│   ├── data_quality/          # Member 3 cleaning summary, rejected records & quality report
│   ├── database/              # Member 4 load audit, 38-check validation report, 16 KPI query outputs
│   ├── business/              # Member 5 business intelligence CSV reports (18 files) & summary
│   ├── reconciliation/        # Member 5 reconciliation summary, details & 6 scenario CSVs
│   └── dashboard/             # Star Schema view exports & SQL-vs-DAX parity checks
├── scripts/                   # verify_starter_data.py
├── sql/
│   ├── schema_contract.sql    # Shared canonical MySQL 8.0 contract
│   ├── schema/                # create_database.sql, create_tables.sql, indexes.sql, constraints.sql
│   ├── load/                  # Idempotent staging-to-target SQL upserts (load_*.sql)
│   ├── validation/            # Count, FK, duplicate & amount SQL validations
│   ├── analytics/             # core_kpis.sql (16 KPIs) & business_reports.sql (17 BI views)
│   ├── reconciliation/        # reconciliation_checks.sql (6 scenarios + payment coverage distinction)
│   └── bi/                    # star_schema_views.sql (5 Conformed Dimensions + 5 Grain-Isolated Facts)
├── src/
│   ├── profiling/             # Member 1 profiling modules
│   ├── integration/           # Member 2 mapping & order consolidation modules
│   ├── cleaning/              # Member 3 standardization, calculation, quarantine & quality modules
│   ├── database/              # Member 4 config, connections, DDL runners, loaders & validator
│   ├── analytics/             # Member 5 business analytics & Star Schema parity validator
│   └── reconciliation/        # Member 5 deterministic 6-scenario reconciliation engine
├── tests/                     # 27 pytest suites (profiling, integration, cleaning, database, reconciliation, analytics/BI, 7 acceptance tests, pipeline)
├── .env.example               # Template environment configuration (MYSQL_HOST_PORT=3308)
├── docker-compose.yml         # MySQL 8.0 container with persistent volume & localhost port binding
├── requirements.txt           # Python dependencies
└── run_pipeline.py            # Single-command 21-step orchestrator
```

---

## Loaded MySQL Tables & Verified Counts (`ShopSphere_Ecommerce_DB`)
| Table | Loaded Rows | Source File | Key Rules |
|---|---:|---|---|
| `Customers` | 25 | `data/cleaned/customers_clean.csv` | `C026` merged into `C003` via crosswalk; standardized cities/mobiles/emails |
| `Products` | 12 | `data/cleaned/products_clean.csv` | `PROD112` invalid stock (`N/A`) retained as SQL `NULL` & quarantined |
| `Orders` | 70 | `data/cleaned/orders_clean.csv` | 40 `website` + 30 `mobile`; `WEB-`/`MOB-` deterministic IDs; `total_amount` from items |
| `Order_Items` | 70 | `data/cleaned/order_items_clean.csv` | `<order_id>-01`; `line_amount = quantity * unit_price`; invalid prices retained as `NULL` |
| `Payments` | 69 | `data/cleaned/payments_clean.csv` | `PAY0005` dup removed; `PAY0053` negative amount -> `NULL`; `PAY9999` orphan -> `NULL` FK |
| `Deliveries` | 69 | `data/cleaned/deliveries_clean.csv` | `DEL0056` bad chronology -> `NULL` delivery_date; `DEL9999` orphan -> `NULL` FK |

---

## Key Business & Reconciliation Results (Verified Live)
- **Total Orders:** `70` (`40` website, `30` mobile) | **Gross Order Value:** `₹706,851.00` | **Net Paid Revenue (Order-Linked):** `₹719,763.00`
- **Reconciliation Rollup:** `30` issue instances across `17` distinct affected orders (+ `1` orphan payment `PAY9999`):
  - `ORDER_WITHOUT_PAYMENT`: `2` (`MOB-MOB2006`, `WEB-WEB1010`)
  - `PAYMENT_WITHOUT_ORDER`: `1` (`PAY9999`, `WEB9999`)
  - `PAYMENT_AMOUNT_MISMATCH`: `2` (`WEB-WEB1008` INR `500.00`, `MOB-MOB2008` INR `200.00`)
  - `CANCELLED_WITH_SUCCESSFUL_PAYMENT`: `12`
  - `PAID_WITHOUT_DELIVERY`: `1` (`WEB-WEB1016`)
  - `CANCELLED_ORDER_MARKED_DELIVERED`: `12`
- **Power BI Project:** See [`docs/dashboard_guide.md`](docs/dashboard_guide.md) and [`dashboard/powerbi/DAX_Measures.md`](dashboard/powerbi/DAX_Measures.md).
