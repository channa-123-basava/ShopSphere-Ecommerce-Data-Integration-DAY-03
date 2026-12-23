# ShopSphere | Day 03 | Source discovery

The six raw files contain 249 rows across 38 columns counted across sources. All ten raw and reference files matched the v1 manifest by SHA-256 and row count. See reports/profiling/Source_Profile.xlsx for the full field dictionary, date formats, raw status variants, column mapping and key checks.

## Reproduce on Windows

Open the project root in VS Code. In the terminal run

    python -m pip install pandas PyYAML openpyxl
    python src/profiling/profile_sources.py
    python src/profiling/test_profile.py

Close the workbook before rerunning. Open reports/profiling/profile.html in a browser or Source_Profile.xlsx in Excel. For local execution evidence, screenshot the terminal PASS lines and the HTML overview after running. Original data stays unchanged. If using the team's existing starter, copy only src/profiling, reports/profiling and this document into the matching paths.

## How to read the results

Website has 41 rows and 40 distinct IDs. Mobile has 31 rows and 30 distinct IDs. Payments have 70 rows and 69 IDs. The extra rows repeat WEB1005, MOB2005 and PAY0005 exactly. Count each repeated ID only after its first occurrence. The other sources have 26 customer IDs, 12 products and 69 delivery IDs. Customer IDs alone cannot prove distinct people. C026 maps to C003.

Read text first to preserve identifiers. Parsed_type describes the diagnostic conversion in memory. Dates remain strings and are tested against four formats in Dates. Quotes in Statuses reveal spaces and case differences. Empty or whitespace-only fields count as blanks. C012 lacks email and C020 lacks city. Literal N/A occurs in WEB1022 unit price and PROD112 stock. MOB2019 has a negative price and PAY0053 is a failed payment of INR -120. Flags identify CSV line numbers including the header. Coverage counts distinct missing references, separate from field flags.

## Handoff

Member 2 should retain source_system and source_order_id. Join payments and deliveries by raw order_reference before constructing canonical IDs such as WEB-WEB1001 and MOB-MOB2001. Use the approved product crosswalk for website product_id and mobile item_code. Resolve website customer_id via the identity crosswalk. For mobile orders, strip punctuation and compare the last ten digits to the master. Accept only one distinct canonical customer. Flag C999, PROD999, ITEM999 and the mobile customer on MOB2011 for review.

Member 3 should preserve exceptions and remove only confirmed repeats. Dates use ISO or day-first numeric and abbreviated month formats. Apply aliases from the contract. Keep unmatched payment WEB9999 and delivery MOB2999 for reconciliation. MOB2006 and WEB1010 lack payment rows. MOB2006 and WEB1016 lack delivery rows. Presence does not imply successful payment. Member 5 should independently reconcile amounts and statuses.

## Workflow

```mermaid
flowchart TD
 A[Six source files] --> C[Verify manifest]
 B[Four reference files] --> C
 C --> D[Profile fields and keys]
 D --> E[Compare order columns]
 D --> F[Check reference coverage]
 E --> G[Excel and HTML reports]
 F --> G
 G --> H[Member 2 integration]
```

## CSV reports
source_profile.csv contains one row per field. Null_pct counts blank fields divided by source rows, expressed as a percentage. The first nonblank example is masked with A for letters and 9 for digits. Parsed_type uses valid numeric observations for numeric fields. See Flags for exceptions. duplicate_key_report.csv lists every affected row including the first. IDs are scoped to their source. All three repeated keys are exact copies. No conflicting keys were found. Share both CSVs and the Excel workbook with Members 2 and 3 along with data/reference/known_test_scenarios.csv from the starter.
