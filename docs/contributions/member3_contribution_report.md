# Individual Contribution Report — Member 3

- **Member:** Member 3
- **Assigned role:** Data Cleaning and Transformation Engineer
- **Branch:** `day03/member3-cleaning`
- **Files/modules owned:** `src/cleaning/`, `data/cleaned/`, `data/quarantine/`, `reports/data_quality/`, `tests/test_cleaning.py`

## Task assigned
Remove confirmed duplicates by business key (quarantining conflicts), standardize mobile numbers, emails, cities, dates, and statuses, cast and reject invalid/negative numeric fields, compute `Line Amount = Quantity x Unit Price`, validate customer/product/payment/delivery cross-references, preserve payment discrepancies and rejected records separately, and generate cleaning statistics and unit tests.

## Work completed
- Implemented modular cleaners for all entities producing six MySQL-ready CSVs in `data/cleaned/`: `customers_clean.csv` (25), `products_clean.csv` (12), `orders_clean.csv` (70), `order_items_clean.csv` (70), `payments_clean.csv` (69), and `deliveries_clean.csv` (69).
- Quarantined all 17 source anomalies (3 exact duplicates, 1 alias merge `C026->C003`, 13 nullified field rejections) with raw JSON records and reasons in `data/quarantine/rejected_records.csv` and per-entity quarantine CSVs.
- Preserved cross-table discrepancies (2 payment amount mismatches `WEB-WEB1008` INR 500 & `MOB-MOB2008` INR 200, 2 missing payments, 1 orphan payment, 2 missing deliveries, 1 orphan delivery, 12 cancelled-with-payment/delivered) in `reports/data_quality/`.

## Python implementation
- `src/cleaning/__init__.py`
- `src/cleaning/clean_customers.py`
- `src/cleaning/clean_products.py`
- `src/cleaning/calculate_order_amounts.py`
- `src/cleaning/clean_orders.py`
- `src/cleaning/clean_payments.py`
- `src/cleaning/clean_deliveries.py`
- `src/cleaning/validate_records.py`
- `src/cleaning/generate_data_quality_report.py`

## Validation
- Executed `python src/cleaning/generate_data_quality_report.py` -> zero row-count variance across all datasets.
- Executed `pytest tests/test_cleaning.py -v` -> `4 passed` covering standardization, numeric rejection, amount formulas, deduplication conflicts, and end-to-end clean outputs.

## Problems faced and resolution
- **Issue:** Rejecting entire rows with partial invalid fields (e.g., `WEB1011` unknown customer or `WEB1022` `N/A` unit price) would have turned valid downstream payments (`PAY0010`, `PAY0021`) into false orphans.
- **Resolution:** Rejected only the offending field values to `NULL` in `data/cleaned/` while logging full raw source records and reasons in `data/quarantine/rejected_records.csv`, keeping order-level reconciliation accurate.

## GitHub evidence
- Commit: `6bd040f` (`feat(cleaning): implement Member 3 data cleaning, quarantine, and quality reports`)
- Merge into integration branch: `a434347`
