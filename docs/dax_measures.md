# ShopSphere DAX Measures Reference & SQL Parity Matrix

See [`dashboard/powerbi/DAX_Measures.md`](../dashboard/powerbi/DAX_Measures.md) for the full DAX source definitions inside the Power BI semantic model (`_Measures`).

## Verified SQL vs DAX Parity Summary (Live `ShopSphere_Ecommerce_DB`)
| Measure Name | Folder | DAX Expression Summary | Verified Live Value |
|---|---|---|---:|
| `Total Orders` | Orders | `DISTINCTCOUNT(FactOrders[order_id])` | `70` |
| `Website Orders` | Orders | `CALCULATE([Total Orders], DimSource[source_system] = "website")` | `40` |
| `Mobile Orders` | Orders | `CALCULATE([Total Orders], DimSource[source_system] = "mobile")` | `30` |
| `Gross Order Value` | Revenue | `SUM(FactOrderItems[line_amount])` | `₹706,851.00` |
| `Active Order Value` | Revenue | `SUM(FactOrderItems[active_line_amount])` | `₹513,192.00` |
| `Successful Payment Amount` | Payments | `CALCULATE(SUM(FactPayments[payment_amount]), FactPayments[payment_status] = "successful")` | `₹723,561.00` |
| `Order-Linked Successful Payment` | Payments | `CALCULATE(..., FactPayments[is_orphan_payment] = 0)` | `₹722,262.00` |
| `Refunded Payment Amount` | Payments | `CALCULATE(SUM(FactPayments[payment_amount]), FactPayments[payment_status] = "refunded")` | `₹2,499.00` |
| `Net Paid Revenue` | Revenue | `[Order-Linked Successful Payment] - [Refunded Payment Amount]` | `₹719,763.00` |
| `Average Order Value` | Revenue | `DIVIDE([Gross Order Value], [Total Orders], 0)` | `₹10,097.87` |
| `Unique Customers` | Customers | `CALCULATE(DISTINCTCOUNT(FactOrders[customer_id]), NOT ISBLANK(FactOrders[customer_id]))` | `25` |
| `Repeat Customers` | Customers | Customers with `DISTINCTCOUNT(FactOrders[order_id]) > 1` (excl. `UNKNOWN`) | `24` |
| `Cancelled Orders` | Orders | `CALCULATE([Total Orders], DimOrderStatus[order_status] = "cancelled")` | `12` |
| `Delivered Orders` | Orders | `CALCULATE([Total Orders], DimOrderStatus[order_status] = "delivered")` | `11` |
| `Returned Orders` | Orders | `CALCULATE([Total Orders], DimOrderStatus[order_status] = "returned")` | `9` |
| `Failed Payments` | Payments | `CALCULATE(COUNTROWS(FactPayments), FactPayments[payment_status] = "failed")` | `2` |
| `Failed Payment Amount` | Payments | `COALESCE(CALCULATE(SUM(FactPayments[payment_amount]), FactPayments[payment_status] = "failed"), 0)` | `₹0.00` |
| `Pending Deliveries` | Delivery | `FactDeliveries[delivery_status] IN {"pending","dispatched","in_transit"}` | `3` |
| `Missing Payment Orders` | Reconciliation | `FactReconciliation[issue_type] = "ORDER_WITHOUT_PAYMENT"` | `2` |
| `Orphan Payments Count` | Reconciliation | `FactReconciliation[issue_type] = "PAYMENT_WITHOUT_ORDER"` | `1` |
| `Payment Mismatch Count` | Reconciliation | `FactReconciliation[issue_type] = "PAYMENT_AMOUNT_MISMATCH"` | `2` |
| `Cancelled Paid Orders` | Reconciliation | `FactReconciliation[issue_type] = "CANCELLED_WITH_SUCCESSFUL_PAYMENT"` | `12` |
| `Paid Without Delivery` | Reconciliation | `FactReconciliation[issue_type] = "PAID_WITHOUT_DELIVERY"` | `1` |
| `Cancelled Delivered Count` | Reconciliation | `FactReconciliation[issue_type] = "CANCELLED_ORDER_MARKED_DELIVERED"` | `12` |
| `Reconciliation Issue Count` | Reconciliation | `COUNTROWS(FactReconciliation)` | `30` |
| `Distinct Affected Orders` | Reconciliation | `CALCULATE(DISTINCTCOUNT(FactReconciliation[order_id]), NOT ISBLANK(FactReconciliation[order_id]))` | `17` |
| `Cancellation Rate` | Ratios | `DIVIDE([Cancelled Orders], [Total Orders], 0)` | `17.14%` |
| `Delivery Completion Rate` | Ratios | `DIVIDE(Delivered FactDeliveries, Total FactDeliveries, 0)` | `94.20%` |
| `Successful Payment Rate` | Ratios | `DIVIDE(Successful FactPayments, Total FactPayments, 0)` | `94.20%` |
