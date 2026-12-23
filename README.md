# ShopSphere Unified E-Commerce Data Integration Platform

**Day 03 E-Commerce Data Integration Hackathon — Members 1 through 4 Implementation**

ShopSphere integrates separate Website and Mobile Application order streams with customer, product, payment, and delivery datasets into a single validated, idempotent MySQL 8.0 data warehouse (`ShopSphere_Ecommerce_DB`) ready for business analytics and reconciliation (Member 5).

---

## Verified Local Environment & MySQL Port Configuration
- **Database Engine:** MySQL 8.0 (`mysql:8.0` Docker container `shopsphere-mysql`)
- **Verified Free Host Port:** `3308` (`127.0.0.1:3308` -> container `3306`)
  - *Why not 3306 or 3307?* Host port `3306` is occupied by the local Windows `MySQL80` service, and host port `3307` is occupied by the existing `banking_transaction_mysql` container. Port `3308` was verified unused and clear of Windows TCP exclusion ranges.
- **Persistent Volume:** `shopsphere_mysql_data` mapped to `/var/lib/mysql` (persists across container restarts).
- **Databases:** `ShopSphere_Ecommerce_DB` (exact six core tables) + `ShopSphere_Staging` (staging tables and `etl_batch_audit`).

---

## Quickstart & Single-Command Execution

### 1. Prerequisites
- Python 3.12 (or 3.11+)
- Docker Desktop / Docker Engine with Docker Compose v2+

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

### 4. Run the Complete End-to-End Pipeline (Steps 1–13)
```powershell
python run_pipeline.py
```
`run_pipeline.py` automatically verifies raw dataset hashes, runs Member 1 profiling, runs Member 2 order/customer/product mapping & integration, runs Member 3 cleaning & quarantine generation, checks/starts MySQL on port `3308`, creates schemas/tables/indexes/constraints, loads all six core tables idempotently using SHA-256 `record_hash` change detection, validates all foreign keys and totals, executes all 16 core KPI SQL queries, and generates execution logs and summaries.

---

## Automated Verification & Test Commands
```powershell
# Verify raw & reference starter datasets against MANIFEST.json
python scripts/verify_starter_data.py

# Run complete unit, integration, cleaning, database, Docker persistence, and pipeline tests
pytest -v

# Run Member 2 standalone acceptance suite
python src/integration/test_member2.py

# Run individual stage scripts
python src/profiling/generate_profile_report.py
python src/integration/integrate_orders.py
python src/cleaning/generate_data_quality_report.py
python src/database/load_all_data.py
python src/database/validate_database.py
```

---

## Repository Structure
```text
├── config/                    # Shared contract (project_contract.yaml)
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
│   ├── member5_handover.md    # Connection details, schema & SQL interface for Member 5
│   └── contributions/         # Individual reports for Members 1, 2, 3, and 4
├── logs/                      # Pipeline execution logs (pipeline_run.log)
├── reports/
│   ├── profiling/             # Member 1 CSV & TXT profiling reports
│   ├── data_quality/          # Member 3 cleaning summary, rejected records & quality report
│   └── database/              # Member 4 load audit, 38-check validation report, 16 KPI query outputs
├── scripts/                   # verify_starter_data.py
├── sql/
│   ├── schema_contract.sql    # Shared canonical MySQL 8.0 contract
│   ├── schema/                # create_database.sql, create_tables.sql, indexes.sql, constraints.sql
│   ├── load/                  # Idempotent staging-to-target SQL upserts (load_*.sql)
│   ├── validation/            # Count, FK, duplicate & amount SQL validations
│   └── analytics/             # core_kpis.sql (16 business queries prepared for Member 5)
├── src/
│   ├── profiling/             # Member 1 profiling modules
│   ├── integration/           # Member 2 mapping & order consolidation modules
│   ├── cleaning/              # Member 3 standardization, calculation, quarantine & quality modules
│   └── database/              # Member 4 config, connections, DDL runners, loaders & validator
├── tests/                     # Pytest test suites (profiling, integration, cleaning, database, pipeline)
├── .env.example               # Template environment configuration (MYSQL_HOST_PORT=3308)
├── docker-compose.yml         # MySQL 8.0 container with persistent volume & localhost port binding
├── requirements.txt           # Python dependencies
└── run_pipeline.py            # Single-command 13-step orchestrator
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

## Member 5 Handover
See [`docs/member5_handover.md`](docs/member5_handover.md) and [`sql/analytics/core_kpis.sql`](sql/analytics/core_kpis.sql) for database connection setup, the 16 reusable business queries, preserved financial/operational discrepancies, and remaining Member 5 tasks (reconciliation engine & BI dashboard).
