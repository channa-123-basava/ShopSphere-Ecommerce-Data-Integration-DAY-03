# ShopSphere Data Cleaning & Quality Report (Member 3)

## Execution Command
```bash
python src/cleaning/generate_data_quality_report.py
```

## Cleaning Summary (Raw -> Cleaned -> Quarantine)
| Dataset | Raw Rows | Clean Rows | Removed / Merged | Nullified Field Rejects | Quarantine Entries | Variance |
|---|---:|---:|---:|---:|---:|---:|
| `customers` | 26 | 25 | 1 | 2 | 3 | 0 |
| `products` | 12 | 12 | 0 | 1 | 1 | 0 |
| `orders (website+mobile)` | 72 | 70 | 2 | 6 | 8 | 0 |
| `order_items` | 70 | 70 | 0 | 0 | 0 | 0 |
| `payments` | 70 | 69 | 1 | 2 | 3 | 0 |
| `deliveries` | 69 | 69 | 0 | 2 | 2 | 0 |

## Quarantine Breakdown by Rejection Reason
| Rejection Reason | Count |
|---|---:|
| `APPROVED_CUSTOMER_ALIAS` | 1 |
| `EXACT_DUPLICATE` | 3 |
| `INVALID_DELIVERY_CHRONOLOGY` | 1 |
| `INVALID_OR_NEGATIVE_PAYMENT_AMOUNT` | 1 |
| `INVALID_OR_NEGATIVE_UNIT_PRICE` | 2 |
| `INVALID_STOCK_QUANTITY` | 1 |
| `MISSING_OR_INVALID_CITY` | 1 |
| `MISSING_OR_INVALID_EMAIL` | 1 |
| `ORPHAN_ORDER_REFERENCE` | 2 |
| `UNMATCHED_CUSTOMER_REFERENCE` | 2 |
| `UNMATCHED_PRODUCT_REFERENCE` | 2 |

## Cross-Dataset Validation Checks (Preserved for Reconciliation)
| Check / Anomaly | Count |
|---|---:|
| `CANCELLED_ORDER_DELIVERED` | 12 |
| `CANCELLED_ORDER_WITH_SUCCESSFUL_PAYMENT` | 12 |
| `DELIVERY_WITHOUT_ORDER` | 1 |
| `ORDER_UNKNOWN_CUSTOMER` | 2 |
| `ORDER_UNKNOWN_PRODUCT` | 2 |
| `ORDER_WITHOUT_DELIVERY` | 2 |
| `ORDER_WITHOUT_PAYMENT` | 2 |
| `PAID_ORDER_WITHOUT_DELIVERY` | 1 |
| `PAYMENT_AMOUNT_MISMATCH` | 2 |
| `PAYMENT_PRESENT_NO_SUCCESSFUL_PAYMENT` | 4 |
| `PAYMENT_WITHOUT_ORDER` | 1 |
| `UNVERIFIABLE_ORDER_AMOUNT` | 2 |
