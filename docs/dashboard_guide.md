# ShopSphere Power BI Management Dashboard Guide

**Artifact Location:** [`dashboard/powerbi/ShopSphere_Executive_Dashboard.pbip`](../dashboard/powerbi/ShopSphere_Executive_Dashboard.pbip)  
**Target Database:** `127.0.0.1:3308` -> `ShopSphere_Ecommerce_DB` (MySQL 8.0)  
**Storage Mode:** Import Mode (10 Star Schema SQL views + `_Measures` DAX table)

---

## 1. Prerequisites & Connector Setup
1. **MySQL 8.0 Container Running:** Start Docker Desktop and run `docker compose up -d` (binds `127.0.0.1:3308->3306`).
2. **Power BI Desktop:** Verified installed (`2.161.851.0`). Supports `.pbip` + TMDL semantic models natively.
3. **MySQL Connector/NET (Required for Live Power BI Refresh):**
   - Power BI Desktop's `MySQL.Database(DbServer, DbName)` connector requires Oracle **MySQL Connector/NET** (`MySql.Data.MySqlClient` registered in the Windows .NET GAC).
   - *Environment Audit Finding:* On this workstation, neither MySQL Connector/NET nor MySQL Connector/ODBC is currently installed, and `MySQLInstallerConsole.exe` requires Administrator privileges (`C:\ProgramData\MySQL\...`).
   - **Action Required for Live Refresh:** Install **MySQL Connector/NET 8.0.x / 9.x** as an Administrator, open `dashboard/powerbi/ShopSphere_Executive_Dashboard.pbip`, enter your `.env` `DB_USER` and `DB_PASSWORD` securely in Power BI's credential prompt (never saved in Git or M scripts), and click **Refresh**.
   - **Offline / Automated Validation Snapshots:** Live MySQL outputs for all 10 Star Schema views are continuously exported by `src/analytics/validate_bi_model.py` into `reports/dashboard/star_schema_exports/*.csv`, and 23/23 core DAX-vs-SQL parity checks are recorded in `reports/dashboard/dax_sql_reconciliation.csv`.

---

## 2. Star Schema & Anti-Fan-Out Rules
- See [`docs/powerbi_data_model.md`](powerbi_data_model.md) and [`sql/bi/star_schema_views.sql`](../sql/bi/star_schema_views.sql).
- Five Conformed Dimensions (`DimDate`, `DimCustomer`, `DimProduct`, `DimSource`, `DimOrderStatus`) filter five isolated Fact tables (`FactOrders`, `FactOrderItems`, `FactPayments`, `FactDeliveries`, `FactReconciliation`) strictly along **One-to-Many single-direction** relationships.
- Role-playing `DimDate` supports active `order_date_key` across all facts plus inactive `payment_date_key` (`FactPayments`) and `delivery_date_key` (`FactDeliveries`) activated via `USERELATIONSHIP(...)`.

---

## 3. Five-Page Executive Dashboard Architecture (16:9 Canvas)

### Page 1 — `1. Executive Overview` (`ShopSphere | E-Commerce Business Overview`)
- **KPI Cards:** `Total Orders` (70), `Gross Order Value` (₹706,851.00), `Successful Payment Amount` (₹723,561.00), `Average Order Value` (₹10,097.87), `Unique Customers` (25), `Reconciliation Issues` (30).
- **Visuals:**
  1. Monthly Revenue Trend (Line Chart: `Gross Order Value` vs `Net Paid Revenue` by `DimDate[month_year]`)
  2. Website vs Mobile Performance (Clustered Column: `Total Orders` & `Gross Order Value`)
  3. Order Status Distribution (Donut Chart: `DimOrderStatus[status_label]`)
  4. Revenue by Product Category (Horizontal Bar Chart sorted descending)
  5. Sales by City (Horizontal Bar Chart via `DimCustomer[city]`)
  6. Recent Business Alerts (Table of `FactReconciliation` issues & differences)

### Page 2 — `2. Sales & Product Analytics` (`Sales Performance & Product Intelligence`)
- **Visuals:**
  1. Monthly Revenue Trend (Line Chart: `Gross Order Value` vs `Active Order Value`)
  2. Sales by Category (Horizontal Bar Chart)
  3. Top 10 Products by Sales Value (Ranked Bar Chart with `TopN = 10` visual filter)
  4. Units Sold vs Revenue Scatter Plot (by Product & Category)
  5. Source System Contribution by Month (Stacked Column Chart)
  6. Product Sales & Low-Stock Risk Monitor Table (`Product ID`, `Product Name`, `Category`, `Units Sold`, `Sales Amount`, `Available Stock`, `Stock Risk`) with conditional red highlighting where `is_low_stock = 1` (`stock_quantity <= 5` or `NULL`, configured in `config/project_contract.yaml`).

### Page 3 — `3. Customer & Geo Analytics` (`Customer Intelligence & Regional Performance`)
- **KPI Strip:** `Unique Customers` (25), `Repeat Customers` (24), `Orders Per Customer` (2.72 known / 2.80 total), `Avg Customer Purchase Value` (₹28,078.32), `One-Time Customers` (1).
- **Visuals:**
  1. Top 10 Customers by Purchase Value (Horizontal Bar Chart with `TopN = 10`)
  2. Sales by City (Horizontal Bar Chart)
  3. New vs Repeat Customers (Donut Chart: `DimCustomer[customer_segment]`)
  4. Customer Purchase Frequency Distribution (Column Chart by `lifetime_orders`)
  5. Customer Purchase & Regional Detail Table

### Page 4 — `4. Payment & Delivery` (`Payment & Fulfillment Monitoring`)
- **Local Page Slicers:** `Payment Status`, `Delivery Status`, `Payment Method` (alongside the 5 global synced slicers).
- **KPI Cards:** `Successful Payment Amount` (₹723,561.00), `Failed Payment Amount` (₹0.00), `Pending Deliveries` (3), `Paid Without Delivery` (1).
- **Visuals:**
  1. Payment Status Distribution (Donut Chart)
  2. Payment Method Performance by Status (Stacked Column Chart)
  3. Delivery Status Distribution (Horizontal Bar Chart)
  4. Delivered vs Returned Orders Comparison (Clustered Column Chart)
  5. Order Status vs Payment Status Matrix (Pivot Table)

### Page 5 — `5. Reconciliation Control` (`Order Reconciliation & Data Quality Control`)
- **KPI Cards:** `Total Reconciliation Issues` (30), `Distinct Affected Orders` (17), `Missing Payment Orders` (2), `Payment Mismatches` (2), `Cancelled Paid Orders` (12), `Paid Without Delivery` (1).
- **Visuals:**
  1. Issues by Type (Horizontal Bar Chart across all 6 scenarios)
  2. Reconciliation Issues by Month (Column Chart)
  3. Expected vs Paid Amount by Issue Type (Clustered Bar Chart)
  4. Difference Amount Distribution (Absolute INR by Order ID)
  5. Interactive Reconciliation Control Table (`Order ID`, `Source System`, `Customer`, `Order Date`, `Order Status`, `Payment Status`, `Delivery Status`, `Order Amount`, `Paid Amount`, `Amount Difference`, `Issue Type`, `Severity`) with conditional highlighting (`CRITICAL` = red, `HIGH` = amber) and Power BI `Export data` enabled.

### Page 6 — `Order Drill-Through` (`Order & Payment Drill-Through Detail`)
- Right-click any `Order ID` in Pages 1–5 -> **Drill through -> Order Drill-Through** to inspect Order Financial Summary, Payment Transactions, Delivery Tracking, and Reconciliation Exceptions for that single order.

---

## 4. Global Filters, Navigation & Enterprise Theme
- **Synced Slicers Across All 5 Pages:** `Order Date`, `Source System`, `City`, `Product Category`, `Order Status`.
- **Header Navigation & Reset:** Top dark-navy header bar (`#0B1F3A`) includes page jump buttons and a teal **Clear Filters** bookmark button (`BookmarkClearFilters`).
- **Color Palette (`ShopSphere_Enterprise_Theme.json`):** Dark Navy `#0B1F3A`, Teal `#0D9488`, Success Green `#16A34A`, Pending Amber `#D97706`, Critical Red `#DC2626`, Neutral Canvas `#F4F6FA`.

---

## 5. Refresh & Verification Checklist
1. Verify `MySQL Connector/NET` is installed on Windows.
2. Open `dashboard/powerbi/ShopSphere_Executive_Dashboard.pbip` in Power BI Desktop.
3. Confirm `DbServer = "127.0.0.1:3308"` and `DbName = "ShopSphere_Ecommerce_DB"` under **Transform Data -> Manage Parameters**.
4. Click **Refresh** and authenticate using `.env` `DB_USER` / `DB_PASSWORD` (Database credential type).
5. Verify Page 1–5 KPI cards match [`reports/dashboard/dax_sql_reconciliation.csv`](../reports/dashboard/dax_sql_reconciliation.csv).
