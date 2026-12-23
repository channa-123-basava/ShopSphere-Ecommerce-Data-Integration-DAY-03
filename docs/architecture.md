# ShopSphere System Architecture

![ShopSphere Architecture Diagram](architecture_diagram.png)

## 1. End-to-End 21-Step Pipeline Flow (`run_pipeline.py`)
```mermaid
flowchart LR
    RAW["data/raw/ (6 CSVs) + data/reference/ (4 CSVs)"] --> M1["Member 1: src/profiling/ -> reports/profiling/"]
    RAW --> M2["Member 2: src/integration/ -> data/processed/unified_orders.csv"]
    M1 --> M2
    M2 --> M3["Member 3: src/cleaning/ -> data/cleaned/ (6 CSVs) + data/quarantine/"]
    M3 --> STG["Member 4: ShopSphere_Staging (stg_* + etl_batch_audit)"]
    STG -->|"SHA-256 record_hash Upsert"| CORE["Member 4: ShopSphere_Ecommerce_DB (6 Core Tables)"]
    CORE --> VAL["38-Check DB Validation + 16 Core KPIs"]
    VAL --> ANL["Member 5: src/analytics/ -> 18 CSVs in reports/business/"]
    VAL --> REC["Member 5: src/reconciliation/ -> 8 CSVs in reports/reconciliation/"]
    CORE --> BI["Member 5: sql/bi/star_schema_views.sql (5 Dims + 5 Facts)"]
    BI --> PBI["Power BI Project: dashboard/powerbi/ShopSphere_Executive_Dashboard.pbip"]
```

## 2. Relational Database ER Structure (`ShopSphere_Ecommerce_DB`)
```mermaid
erDiagram
    Customers ||--o{ Orders : "customer_id (nullable FK)"
    Orders ||--|{ Order_Items : "order_id (CASCADE)"
    Products ||--o{ Order_Items : "product_id (nullable FK)"
    Orders ||--o{ Payments : "order_id (nullable FK for orphans)"
    Orders ||--o{ Deliveries : "order_id (nullable FK for orphans)"
```

## 3. Power BI Star Schema Reporting Layer (`sql/bi/star_schema_views.sql`)
- **Conformed Dimensions:** `vw_bi_dim_date` (`DimDate`), `vw_bi_dim_customer` (`DimCustomer`), `vw_bi_dim_product` (`DimProduct`), `vw_bi_dim_source` (`DimSource`), `vw_bi_dim_order_status` (`DimOrderStatus`).
- **Grain-Isolated Facts:** `vw_bi_fact_orders` (`FactOrders`), `vw_bi_fact_order_items` (`FactOrderItems`), `vw_bi_fact_payments` (`FactPayments`), `vw_bi_fact_deliveries` (`FactDeliveries`), `vw_bi_fact_reconciliation` (`FactReconciliation`).
- **Central Measures Table (`_Measures`):** 43 DAX measures in INR (`₹`) with 100% SQL parity verified in [`reports/dashboard/dax_sql_reconciliation.csv`](../reports/dashboard/dax_sql_reconciliation.csv).

## 4. Data Lineage & Immutability Guarantees
1. **Immutable Source Layer:** `data/raw/*.csv` and `data/reference/*.csv` are verified against SHA-256 checksums in `data/MANIFEST.json` before profiling and after processing.
2. **Traceable Integration:** Every `Orders` row retains `source_system` (`website` | `mobile`) and `source_order_id`; every `Payments` and `Deliveries` row retains `order_reference_raw`.
3. **Zero Silent Drops:** All rejected rows, merged aliases, exact duplicates, orphan references, and invalid numeric/date cells are preserved with raw JSON payloads and rejection reasons in `data/quarantine/rejected_records.csv` and `reports/data_quality/rejected_records.csv`.
4. **Idempotent Incremental Warehouse Load:** `ShopSphere_Staging` computes and stores a deterministic SHA-256 `record_hash` per business key and merges into `ShopSphere_Ecommerce_DB` only when rows are new or changed.
