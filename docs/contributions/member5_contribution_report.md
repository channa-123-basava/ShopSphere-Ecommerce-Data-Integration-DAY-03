# Individual Contribution Report — Member 5

- **Member:** Member 5
- **Assigned role:** Business Analyst, Order Reconciliation Engineer & Power BI Developer
- **Branch:** `day03/member5-bi-reconciliation`
- **Files/modules owned:** `src/reconciliation/`, `src/analytics/`, `sql/reconciliation/`, `sql/analytics/business_reports.sql`, `sql/bi/`, `reports/business/`, `reports/reconciliation/`, `reports/dashboard/`, `dashboard/powerbi/`, `docs/dashboard_guide.md`, `docs/powerbi_data_model.md`, `docs/dax_measures.md`, `docs/final_project_documentation.md`, `tests/test_reconciliation.py`, `tests/test_analytics_and_bi.py`, `tests/test_acceptance.py`

## Task assigned
Complete Stages 05, 06, and 07 of the Day 03 Hackathon brief on top of the verified Members 1–4 baseline: implement all 6 deterministic order reconciliation scenarios, deliver all 17 MySQL business intelligence analyses and CSV reports, design a fan-out-safe Star Schema reporting layer and Power BI Desktop dashboard (5 pages + drill-through + 43 DAX measures), extend `run_pipeline.py` to all 21 end-to-end steps, execute all 7 formal acceptance tests, and complete final client documentation.

## Work completed
- **Pre-Development Audit (`reports/final_audit_report.md`):** Audited Git branches/PRs, code modules, live MySQL 8.0.46 container (`127.0.0.1:3308`), and Power BI Desktop (`2.161.851.0`) + MySQL connector availability. Identified and fixed a view-collision bug in `src/database/validate_database.py` (`SHOW FULL TABLES WHERE Table_type = 'BASE TABLE'`) so BI views never break Member 4's 6-table validation.
- **Order Reconciliation Engine (`src/reconciliation/`, `sql/reconciliation/`, `reports/reconciliation/`):** Implemented all 6 mandatory scenarios deterministically (`ORDER_WITHOUT_PAYMENT`: 2, `PAYMENT_WITHOUT_ORDER`: 1, `PAYMENT_AMOUNT_MISMATCH`: 2, `CANCELLED_WITH_SUCCESSFUL_PAYMENT`: 12, `PAID_WITHOUT_DELIVERY`: 1, `CANCELLED_ORDER_MARKED_DELIVERED`: 12). Correctly distinguished missing payments (`2`) from failed (`2`), pending (`1`), and refunded (`1`) payments, excluded unknown/NULL expected totals from amount mismatches, and separated overlapping issue instances (`30`) from distinct affected orders (`17`) + orphan payment (`1`).
- **Business Intelligence Analytics (`src/analytics/run_reports.py`, `sql/analytics/business_reports.sql`, `reports/business/`):** Built fan-out-safe pre-aggregated SQL views and exported 18 business CSV reports covering all 17 required topics (website/mobile split, category & top-10 products, top-10 customers, daily & monthly trends, payment methods, failed payments, cancelled/pending/delivered/returned summaries, city sales, configurable low-stock threshold `<= 5`, repeat customers, and payment mismatch analysis).
- **Power BI Star Schema & 5-Page `.pbip` Dashboard (`sql/bi/star_schema_views.sql`, `dashboard/powerbi/`):** Built 10 Star Schema MySQL views (`vw_bi_dim_*`, `vw_bi_fact_*`), reusable Power Query M scripts (`127.0.0.1:3308`), a complete maintainable `.pbip` + TMDL + PBIR-Legacy project (`ShopSphere_Executive_Dashboard.pbip`) with 5 enterprise pages + Order Drill-Through page, synced global slicers, Clear Filters bookmark, conditional formatting, and 43 DAX measures (`DAX_Measures.md`) reconciling 100% with SQL (`23/23` parity checks in `reports/dashboard/dax_sql_reconciliation.csv`).
- **End-to-End Orchestration & Acceptance Tests (`run_pipeline.py`, `tests/`):** Extended `run_pipeline.py` to all 21 steps and implemented comprehensive reconciliation, analytics, BI parity, and all 7 PDF acceptance test cases.

## Python / SQL / Power BI implementation
- `src/reconciliation/__init__.py`, `reconciliation_rules.py`, `reconcile_orders.py`, `reconciliation_report.py`
- `src/analytics/__init__.py`, `run_reports.py`, `validate_bi_model.py`
- `sql/reconciliation/reconciliation_checks.sql`, `sql/analytics/business_reports.sql`, `sql/bi/star_schema_views.sql`
- `dashboard/powerbi/ShopSphere_Executive_Dashboard.pbip`, `.SemanticModel/`, `.Report/`, `generate_pbip.py`, `DAX_Measures.md`, `power_query/ShopSphere_MySQL_Model.pq`, `themes/ShopSphere_Enterprise_Theme.json`

## Validation & Known Environment Limitation
- **Power BI Desktop Verification:** Opened `ShopSphere_Executive_Dashboard.pbip` directly in installed Power BI Desktop (`2.161.851.0`); verified TMDL semantic model, relationships, DAX measures, slicers, and 6-page layout load cleanly (`docs/screenshots/member5/powerbi_pbip_open.png`).
- **Connector Limitation Reported Honestly:** MySQL Connector/NET (`MySql.Data.MySqlClient`) and MySQL ODBC are not installed on this Windows host (installer requires Admin rights), so live Power BI Desktop refresh could not complete locally. Live Star Schema SQL views (`10/10`), exported CSV snapshots (`reports/dashboard/star_schema_exports/*.csv`), and SQL-vs-DAX parity checks (`23/23 PASS`) were validated directly against live MySQL 8.0.46.

## Problems faced and resolution
- **Issue 1:** Adding `vw_*` reporting views inside `ShopSphere_Ecommerce_DB` caused Member 4's `SHOW TABLES` check (`len == 6`) to fail. **Resolution:** Updated `src/database/validate_database.py` to query `SHOW FULL TABLES WHERE Table_type = 'BASE TABLE'`, keeping the 6 base tables strictly verified while allowing BI views in the same schema.
- **Issue 2:** Power BI `report.json` custom titles and header backgrounds initially appeared under `objects` instead of `vcObjects`. **Resolution:** Relocated container properties (`title`, `background`, `border`) to `vcObjects` and slicer header labels to `objects.header`, verified visually in Power BI Desktop.
