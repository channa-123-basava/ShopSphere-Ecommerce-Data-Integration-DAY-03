# Member 5 Integration Handover — BI Analytics & Reconciliation

**Prepared by:** Members 1–4 (Integration & MySQL Database Engineering)  
**Target Branch for Member 5:** `day03/member5-bi-reconciliation`  
**Status:** Ready for Member 5 development (Dashboard & Reconciliation Engine)

---

## 1. Database Connection Information (No Credentials Exposed)
Configure local access via `.env` (copied from `.env.example`):
- **Host:** `127.0.0.1`
- **Port:** `3308` (`MYSQL_HOST_PORT=3308` -> container `3306`)
- **Database:** `ShopSphere_Ecommerce_DB`
- **User:** `shopsphere_user` (or root per `.env`)
- **Driver:** `PyMySQL` / `SQLAlchemy` (`mysql+pymysql://<user>:<password>@127.0.0.1:3308/ShopSphere_Ecommerce_DB`)
- **Start / Refresh Data:** `docker compose up -d` followed by `python run_pipeline.py`

---

## 2. Final Six-Table Contract Available to Member 5
1. **`Customers`** (`25` rows) — PK `customer_id`; normalized `mobile_number` (10 digits), lowercase `email`, standardized `city` (via `city_standardization.csv`), ISO `registration_date`. `C012.email` and `C020.city` are `NULL` where source was missing.
2. **`Products`** (`12` rows) — PK `product_id`; `PROD112.stock_quantity` is `NULL` (raw `'N/A'`).
3. **`Orders`** (`70` rows) — PK `order_id` (`WEB-<id>` / `MOB-<id>`), `UNIQUE (source_system, source_order_id)`, `source_system` (`website` = 40, `mobile` = 30), `customer_id` (`NULL` for `WEB-WEB1011`, `MOB-MOB2011`), `total_amount` (`NULL` for `WEB-WEB1022`, `MOB-MOB2019`).
4. **`Order_Items`** (`70` rows) — PK `order_item_id` (`<order_id>-01`), FK `order_id`, nullable FK `product_id` (`NULL` for `WEB-WEB1012-01`, `MOB-MOB2012-01`), `line_amount = quantity * unit_price`.
5. **`Payments`** (`69` rows) — PK `payment_id`, nullable FK `order_id` (`NULL` for orphan `PAY9999`), preserved `order_reference_raw`, `payment_amount` (`NULL` for `PAY0053`), `payment_status` (`successful`, `failed`, `pending`, `refunded`).
6. **`Deliveries`** (`69` rows) — PK `delivery_id`, nullable FK `order_id` (`NULL` for orphan `DEL9999`), preserved `order_reference_raw`, `delivery_date` (`NULL` for `DEL0056` chronological error), `delivery_status` (`pending`, `dispatched`, `in_transit`, `delivered`, `returned`, `failed`).

---

## 3. Core Reusable SQL Interface (`sql/analytics/core_kpis.sql`)
All 16 foundational business queries are implemented, verified against live MySQL 8.0, and exported to `reports/database/core_analytics_results.txt`:
1. Total website orders (`40`)
2. Total mobile orders (`30`)
3. Total orders & status breakdown (`70`)
4. Revenue by month (fan-out-safe CTE aggregation)
5. Revenue by source system (`mobile` vs `website`)
6. Sales by product category
7. Top 10 selling products
8. Top 10 customers by purchase value
9. City-wise sales
10. Repeat customers (`24` customers with > 1 order)
11. Failed payments (`PAY0047`, `PAY0053`)
12. Cancelled orders (`12` orders)
13. Pending / in-flight deliveries (`DEL0045`, `DEL0048`, `DEL0029`)
14. Delivered vs returned orders
15. Payment and order amount differences (`WEB-WEB1008` diff INR `500.00`; `MOB-MOB2008` diff INR `200.00`)
16. Low-stock products (`stock_quantity <= 5` or `NULL`: `PROD112`, `PROD111`, `PROD102`, `PROD107`)

---

## 4. Remaining Work for Member 5
1. Implement `sql/reconciliation/reconciliation_checks.sql` & `src/reconciliation/reconcile_orders.py` covering all six reconciliation rules (`ORDER_WITHOUT_PAYMENT`, `PAYMENT_WITHOUT_ORDER`, `PAYMENT_AMOUNT_MISMATCH`, `CANCELLED_WITH_SUCCESSFUL_PAYMENT`, `PAID_WITHOUT_DELIVERY`, `CANCELLED_WITH_DELIVERED`).
2. Generate `reports/business/*.csv` and `reports/reconciliation/*.csv`.
3. Build one management dashboard (Power BI or Excel / Streamlit) connected to `ShopSphere_Ecommerce_DB` (`127.0.0.1:3308`) with filters (`order_date`, `source_system`, `city`, `category`, `order_status`) reconciling KPIs identically to `sql/analytics/core_kpis.sql`.
4. Add `docs/dashboard_guide.md` and final demo evidence.
