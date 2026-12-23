# Individual Contribution Report — Member 1

- **Member:** Member 1
- **Assigned role:** Source Data Discovery & Profiling Engineer
- **Branch:** `day03/member1-profiling`
- **Files/modules owned:** `src/profiling/`, `reports/profiling/`, `docs/source_data_profile.md`, `tests/test_profiling.py`

## Task assigned
Perform non-destructive source discovery across all six raw CSV datasets (`website_orders.csv`, `mobile_orders.csv`, `customers.csv`, `products.csv`, `payments.csv`, `deliveries.csv`) and four reference crosswalks, documenting record counts, column schemas, data types, missing/invalid values, duplicates, customer/product matching risks, and website vs. mobile structural differences.

## Work completed
- Verified all 10 raw and reference CSV files against `data/MANIFEST.json` row counts and SHA-256 hashes before and after profiling.
- Built six modular profiling scripts producing structured CSV reports (`dataset_profile.csv`, `data_type_report.csv`, `missing_values_report.csv`, `duplicate_records_report.csv`, `source_comparison_report.csv`) plus consolidated summaries (`profiling_summary.txt`, `docs/source_data_profile.md`).
- Identified all deliberate anomalies (`WEB1005`, `MOB2005`, `PAY0005` exact duplicates; `C003`/`C026` shared mobile/name alias; `C999`, `9999999999`, `PROD999`, `ITEM999`, `WEB9999`, `MOB2999` unresolved references; `WEB1022` `N/A`, `PROD112` `N/A`, `MOB2019` `-50.00`, `PAY0053` `-120.00`, `DEL0056` chronological inversion).

## Python implementation
- `src/profiling/profile_datasets.py`
- `src/profiling/inspect_data_types.py`
- `src/profiling/inspect_missing_values.py`
- `src/profiling/inspect_duplicates.py`
- `src/profiling/compare_source_orders.py`
- `src/profiling/generate_profile_report.py`

## Validation
- Executed `python src/profiling/generate_profile_report.py` -> all 6 raw datasets profiled, 10/10 manifest SHA-256 checksums unchanged.
- Executed `pytest tests/test_profiling.py -v` -> `2 passed`.

## Problems faced and resolution
- **Issue:** Running `pytest` directly failed module collection with `ModuleNotFoundError: No module named 'src'` because repository root was not on `sys.path`.
- **Resolution:** Added `pytest.ini` (`pythonpath = .`) and path guards in standalone CLI entrypoints so both `pytest` and direct `python src/profiling/*.py` invocations succeed cleanly.

## GitHub evidence
- Commit: `cd8d870` (`feat(profiling): implement Member 1 six-dataset profiling suite and reports`)
- Merge into integration branch: `22a0be7`
