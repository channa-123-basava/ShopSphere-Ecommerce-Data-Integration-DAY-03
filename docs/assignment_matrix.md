# Five-member work allocation — Day 03 ShopSphere

This is the single agreed allocation. Do not create parallel versions of the same output. Every member must work from `data/raw/` and `config/project_contract.yaml`.

| Member | Role | PDF stages | Build and own | Required handoff / acceptance |
|---|---|---|---|---|
| Member 1 | Source Data Discovery & Profiling Engineer | Stage 01 | `src/profiling/`, `reports/profiling/`, `docs/source_data_profile.md` | Load all six source CSVs; report rows, columns, types, nulls, duplicate business keys, date formats, distinct statuses, and likely join keys. Do not alter raw files.
| Member 2 | Data Integration Engineer | Stage 02 | `src/integration/`, `docs/data_mapping.md`, `data/processed/unified_orders.csv` | Map website/mobile order IDs to canonical order IDs; map mobile item codes through product crosswalk; map customer IDs/mobile numbers using the customer crosswalk; combine orders; add `source_system`. Deliver the exact unified schema in the contract.
| Member 3 | Python Data Cleaning & Quality Engineer | Stage 03 | `src/cleaning/`, `data/processed/cleaned_*.csv`, `data/quarantine/`, `reports/data_quality/` | Remove only confirmed duplicates; standardise dates, mobiles, cities and statuses; cast quantity/prices; calculate order amount; flag invalid/missing references; validate amounts; identify missing payment/delivery; produce before/after counts and quality summary. Keep rejected rows auditable.
| Member 4 | MySQL Database Engineer | Stage 04 | `sql/`, `src/database/`, `docs/database_design.md` | Implement the agreed six core tables, PK/FK/indexes, staging/load scripts, repeatable loads and record-count/relationship checks. Preserve source system and raw source references. Demonstrate idempotent incremental upsert.
| Member 5 | Data Analyst & BI / Reconciliation Engineer | Stages 05, 06, 07 | `src/analytics/`, `src/reconciliation/`, `dashboard/`, `reports/business/`, `reports/reconciliation/` | Build all business SQL reports; implement the six reconciliation scenarios from the PDF; create a reconciliation report; build one management dashboard in Power BI or Excel with required filters and KPIs.

## Mandatory integration checkpoints
1. Member 1 publishes the source profile and confirms raw column names.
2. Member 2 publishes the mapping document and unified-orders schema. Member 3 must code against that schema, not invent another.
3. Member 3 publishes cleaned CSV schemas and quality flags. Member 4 loads only those agreed schemas.
4. Member 4 publishes table names/columns and connection instructions. Member 5 writes queries against those exact names.
5. Members 4 and 5 agree the KPI definitions and reconciliation issue codes; all team members use the same definitions in the demo.

## Ownership rule
Only the owner edits their folder. Shared files (`README.md`, `config/project_contract.yaml`, `sql/schema_contract.sql`, reference crosswalks) change only through a pull request approved by at least one other member. Never edit `data/raw/` after the first commit.
