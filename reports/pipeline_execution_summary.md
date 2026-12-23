# ShopSphere End-to-End Pipeline Execution Summary

- **Executed (UTC):** 2026-12-23 06:25:47 -> 2026-12-23 06:25:52
- **Target MySQL Endpoint:** `127.0.0.1:3308` -> `ShopSphere_Ecommerce_DB`

## Pipeline Stage Results
| Step | Stage | Status | Duration (s) |
|---|---|---|---:|
| 01 | Verify source datasets and MANIFEST checksums | **PASS** | 0.031 |
| 02 | Execute Member 1 source data profiling | **PASS** | 0.703 |
| 03 | Execute Member 2 customer and product mapping | **PASS** | 0.0 |
| 04 | Integrate website and mobile orders | **PASS** | 0.078 |
| 05 | Execute Member 3 cleaning and transformation | **PASS** | 0.078 |
| 06 | Validate processed and cleaned datasets | **PASS** | 0.016 |
| 07 | Start/check MySQL 8.0 service | **PASS** | 0.14 |
| 08 | Create ShopSphere_Ecommerce_DB and ShopSphere_Staging | **PASS** | 0.313 |
| 09 | Create all six core tables, staging tables, indexes, and constraints | **PASS** | 1.031 |
| 10 | Load all cleaned datasets into MySQL idempotently | **PASS** | 1.063 |
| 11 | Run database integrity and relationship validation | **PASS** | 0.468 |
| 12 | Execute 16 core SQL analytics queries | **PASS** | 0.266 |
| 13 | Generate final pipeline execution summary | **PASS** | <0.01 |

## Database Load Summary (Latest Batch)
| Table | Staged | Inserted | Updated | Unchanged | Status |
|---|---:|---:|---:|---:|---|
| `Customers` | 25 | 0 | 0 | 25 | SUCCESS |
| `Products` | 12 | 0 | 0 | 12 | SUCCESS |
| `Orders` | 70 | 0 | 0 | 70 | SUCCESS |
| `Order_Items` | 70 | 0 | 0 | 70 | SUCCESS |
| `Payments` | 69 | 0 | 0 | 69 | SUCCESS |
| `Deliveries` | 69 | 0 | 0 | 69 | SUCCESS |

## Database Row Counts Verified
| Table | Verified Rows |
|---|---:|
| `Customers` | 25 |
| `Products` | 12 |
| `Orders` | 70 |
| `Order_Items` | 70 |
| `Payments` | 69 |
| `Deliveries` | 69 |
