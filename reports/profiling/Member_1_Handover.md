# ShopSphere | Stage 1 handover
Use the original data/raw files, data/reference crosswalks and config/project_contract.yaml. Review reports/profiling/Source_Profile.xlsx, source_profile.csv and duplicate_key_report.csv.

## Member 2 — Integration
- Compare website and mobile fields in Order mapping. Preserve source_system and source_order_id. Keep a lookup from raw order_reference to the canonical ID for payments and deliveries.
- Use the product crosswalk for product_id and item_code. Flag PROD999 and ITEM999.
- Use the identity crosswalk, including C026 to C003. Compare normalized phones only when they resolve to one canonical customer. Review website customer C999 and mobile order MOB2011.
- Expect 72 raw order rows and 70 distinct source order IDs. Preserve exceptions for Member 3.

## Member 3 — Cleaning
- Check WEB1005, MOB2005 and PAY0005 against duplicate_key_report.csv before removing the extra copies.
- Review C012 email, C020 city, WEB1022 unit price, PROD112 stock, MOB2019 price and PAY0053 amount. Keep rejected records traceable.
- Apply date and status rules from the contract. Preserve unmatched payment reference WEB9999 and delivery reference MOB2999 for reconciliation.
- MOB2006 and WEB1010 lack payment records. MOB2006 and WEB1016 lack delivery records. Payment presence alone does not establish success.
