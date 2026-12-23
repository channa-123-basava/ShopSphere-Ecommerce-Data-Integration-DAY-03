# ShopSphere | Member 1 testing and error record
23 December 2026 • Windows • Python 3.12

## Reproduce
Close Source_Profile.xlsx and run these commands from the project root.

    python src/profiling/profile_sources.py
    python src/profiling/test_profile.py

## Local validation
| Check | Expected and observed | Result |
|---|---|---|
| Input integrity | 10 file hashes and row counts match the manifest | Pass |
| Source volumes | Website 41, mobile 31, customers 26, products 12, payments 70, deliveries 69 | Pass |
| Customer blanks | C012 email and C020 city | Pass |
| Exact repeats | WEB1005 lines 6 and 42, MOB2005 lines 6 and 32, PAY0005 lines 6 and 71 | Pass |
| Generated reports | 38 field profiles and three repeated keys in the CSV outputs | Pass |
| Conflict detection | Synthetic rows with the same ID and different amounts flagged as conflicting | Pass |

The terminal confirmed 10 regression checks plus both CSV reports and conflict detection. The checks confirm that the profiler detected the expected issues. Raw records still require downstream cleaning.

## Execution error
Both scripts returned Errno 2 when launched from the Windows user folder. Switching to the project root resolved the relative paths. Both commands then passed.

## Source exceptions
WEB1022 unit price and PROD112 stock contain N/A. MOB2019 price and PAY0053 payment amount are negative. These were reported without changing source values. See the Flags and Coverage worksheets for affected records.
