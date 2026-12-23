# ShopSphere Order Reconciliation Report (Member 5)

## Executive Reconciliation Rollup
- **Total Issue Instances (Across 6 Scenarios):** `30`
- **Distinct Affected Orders:** `17` *(note: cancelled orders appear in both Scenario 4 and Scenario 6; issues are not blindly summed as unique orders)*
- **Orphan Payment Records (No Order Match):** `1`

## Scenario Breakdown
| Issue Type | Severity | Issue Instances | Distinct Orders | Output CSV |
|---|---|---:|---:|---|
| `ORDER_WITHOUT_PAYMENT` | HIGH | 2 | 2 | `missing_payments.csv` |
| `PAYMENT_WITHOUT_ORDER` | CRITICAL | 1 | 0 | `orphan_payments.csv` |
| `PAYMENT_AMOUNT_MISMATCH` | HIGH | 2 | 2 | `payment_mismatches.csv` |
| `CANCELLED_WITH_SUCCESSFUL_PAYMENT` | CRITICAL | 12 | 12 | `cancelled_successful_payments.csv` |
| `PAID_WITHOUT_DELIVERY` | HIGH | 1 | 1 | `paid_without_delivery.csv` |
| `CANCELLED_ORDER_MARKED_DELIVERED` | CRITICAL | 12 | 12 | `cancelled_delivered.csv` |

## Payment Status Distinction (Scenario 1 Safeguard)
| Order Payment Coverage | Order Count | Classified as Missing Payment? |
|---|---:|---|
| `NO_PAYMENT_RECORD` | 2 | YES (`ORDER_WITHOUT_PAYMENT`) |
| `failed` | 2 | NO (Payment row exists) |
| `pending` | 1 | NO (Payment row exists) |
| `refunded` | 1 | NO (Payment row exists) |
| `successful` | 64 | NO (Payment row exists) |
