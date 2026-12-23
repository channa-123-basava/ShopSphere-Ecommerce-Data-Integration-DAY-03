# ShopSphere Business Intelligence Report (Member 5)

- **Database Source:** `127.0.0.1:3308/ShopSphere_Ecommerce_DB`
- **Configured Low-Stock Threshold:** `stock_quantity <= 5` (plus `NULL` unknown stock)

## Headline KPIs
- **Total Orders:** `70` (`website`: `40`, `mobile`: `30`)
- **Gross Order Value (All 70 Orders):** `INR 706851.00`
- **Active Order Value (Excl. Cancelled & Returned):** `INR 513192.00`
- **Net Paid Revenue (Order-Linked Successful - Refunded):** `INR 719763.00`
- **Average Order Value (Gross / Total Orders):** `INR 10097.87`
- **Unique Known Customers:** `25` | **Repeat Customers (>1 order):** `24`

## Exported CSV Reports (`reports/business/`)
| Report CSV | Row Count |
|---|---:|
| `sales_summary.csv` | 1 |
| `sales_by_source.csv` | 2 |
| `revenue_by_month.csv` | 4 |
| `daily_revenue.csv` | 57 |
| `sales_by_category.csv` | 8 |
| `top_products.csv` | 10 |
| `top_customers.csv` | 10 |
| `city_wise_sales.csv` | 12 |
| `payment_summary.csv` | 5 |
| `failed_payments.csv` | 2 |
| `order_status_summary.csv` | 8 |
| `delivery_summary.csv` | 13 |
| `pending_deliveries.csv` | 3 |
| `cancelled_orders.csv` | 12 |
| `delivered_vs_returned.csv` | 4 |
| `repeat_customers.csv` | 24 |
| `low_stock_high_sales.csv` | 4 |
| `payment_mismatch_analysis.csv` | 2 |
