# ShopSphere System Architecture

![ShopSphere Architecture Diagram](architecture_diagram.png)

## 1. End-to-End Pipeline Flow (`run_pipeline.py`)
```mermaid
flowchart LR
    RAW["data/raw/ (6 CSVs) + data/reference/ (4 CSVs)"] --> M1["Member 1: src/profiling/ -> reports/profiling/"]
    RAW --> M2["Member 2: src/integration/ -> data/processed/unified_orders.csv"]
    M1 --> M2
    M2 --> M3["Member 3: src/cleaning/ -> data/cleaned/ (6 CSVs) + data/quarantine/"]
    M3 --> STG["Member 4: ShopSphere_Staging (stg_* + etl_batch_audit)"]
    STG -->|"Hash-checked Idempotent Upsert"| CORE["Member 4: ShopSphere_Ecommerce_DB (6 Core Tables)"]
    CORE --> VAL["Validation (38/38 checks) + 16 Core KPIs (sql/analytics/core_kpis.sql)"]
    VAL --> M5["Member 5 Handover: Reconciliation & BI Dashboard"]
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

## 3. Data Lineage & Immutability Guarantees
1. **Immutable Source Layer:** `data/raw/*.csv` and `data/reference/*.csv` are verified against SHA-256 checksums in `data/MANIFEST.json` before profiling and after processing.
2. **Traceable Integration:** Every `Orders` row retains `source_system` (`website` | `mobile`) and `source_order_id`; every `Payments` and `Deliveries` row retains `order_reference_raw`.
3. **Zero Silent Drops:** All rejected rows, merged aliases, exact duplicates, orphan references, and invalid numeric/date cells are preserved with raw JSON payloads and rejection reasons in `data/quarantine/rejected_records.csv` and `reports/data_quality/rejected_records.csv`.
4. **Idempotent Incremental Warehouse Load:** `ShopSphere_Staging` computes and stores a deterministic SHA-256 `record_hash` per business key and merges into `ShopSphere_Ecommerce_DB` only when rows are new or changed.
