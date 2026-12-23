# ShopSphere End-to-End Pipeline Execution Summary

- **Executed (UTC):** 2026-12-23 08:42:25 -> 2026-12-23 08:42:28
- **Target MySQL Endpoint:** `127.0.0.1:3308` -> `ShopSphere_Ecommerce_DB`
- **Total Stages Verified:** `21/21`

## Pipeline Stage Results
| Step | Stage | Status | Duration (s) |
|---|---|---|---:|
| 01 | Verify raw datasets and MANIFEST checksums | **PASS** | 0.016 |
| 02 | Execute Member 1 source data profiling | **PASS** | 0.203 |
| 03 | Execute Member 2 customer mapping | **PASS** | 0.016 |
| 04 | Execute Member 2 product mapping | **PASS** | 0.0 |
| 05 | Integrate website and mobile orders | **PASS** | 0.015 |
| 06 | Clean and transform all six datasets | **PASS** | 0.032 |
| 07 | Generate and verify data quality reports | **PASS** | 0.015 |
| 08 | Start/check MySQL 8.0 service | **PASS** | 0.047 |
| 09 | Create or validate ShopSphere_Ecommerce_DB schema | **PASS** | 1.235 |
| 10 | Load Customers idempotently | **PASS** | 0.093 |
| 11 | Load Products idempotently | **PASS** | 0.078 |
| 12 | Load Orders idempotently | **PASS** | 0.11 |
| 13 | Load Order_Items idempotently | **PASS** | 0.109 |
| 14 | Load Payments idempotently | **PASS** | 0.11 |
| 15 | Load Deliveries idempotently | **PASS** | 0.078 |
| 16 | Run database validation and 16 core SQL checks | **PASS** | 0.468 |
| 17 | Execute Member 5 business analytics SQL and exports | **PASS** | 0.5 |
| 18 | Execute Member 5 order reconciliation engine | **PASS** | 0.094 |
| 19 | Verify generated business and reconciliation CSV reports | **PASS** | 0.0 |
| 20 | Generate final pipeline execution summary | **PASS** | <0.01 |
| 21 | Validate Power BI Star Schema reporting views and SQL-DAX parity | **PASS** | 0.656 |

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

## Member 5 Reconciliation Summary
- **Total Issue Instances:** `30`
- **Distinct Affected Orders:** `17` (+ `1` orphan payment)

| Issue Type | Count |
|---|---:|
| `ORDER_WITHOUT_PAYMENT` | 2 |
| `PAYMENT_WITHOUT_ORDER` | 1 |
| `PAYMENT_AMOUNT_MISMATCH` | 2 |
| `CANCELLED_WITH_SUCCESSFUL_PAYMENT` | 12 |
| `PAID_WITHOUT_DELIVERY` | 1 |
| `CANCELLED_ORDER_MARKED_DELIVERED` | 12 |

## Power BI Reporting Views & SQL-DAX Parity (Step 21 PASS)
| Star Schema View | Verified Rows |
|---|---:|
| `DimDate` | 105 |
| `DimCustomer` | 26 |
| `DimProduct` | 13 |
| `DimSource` | 3 |
| `DimOrderStatus` | 9 |
| `FactOrders` | 70 |
| `FactOrderItems` | 70 |
| `FactPayments` | 69 |
| `FactDeliveries` | 69 |
| `FactReconciliation` | 30 |
