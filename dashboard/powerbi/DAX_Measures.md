# ShopSphere Power BI DAX Measures Specification (`_Measures`)

All DAX measures live inside the central `_Measures` table in `ShopSphere_Executive_Dashboard.SemanticModel`. Every definition matches `config/project_contract.yaml`, `sql/analytics/core_kpis.sql`, `sql/analytics/business_reports.sql`, and `sql/bi/star_schema_views.sql`.

---

## Business Metric Rules & Inclusion Decisions
1. **Total Orders:** Always counts `DISTINCTCOUNT(FactOrders[order_id])`, including cancelled and returned orders (status distribution shown separately).
2. **Gross Order Value (Inclusion Rule):** Sums `FactOrderItems[line_amount]` across **all** order statuses (`placed`, `confirmed`, `processing`, `shipped`, `delivered`, `cancelled`, `returned`, `pending`). Orders with invalid/NULL unit prices (`WEB-WEB1022`, `MOB-MOB2019`) contribute `BLANK` (`0`) rather than guessed values. To inspect revenue excluding cancelled/returned orders, use `[Active Order Value]`.
3. **Successful Payment Amount vs Net Paid Revenue:** `Successful Payment Amount` sums `FactPayments[payment_amount]` where `payment_status = "successful"` (all successful transactions, including orphan `PAY9999`). `Net Paid Revenue` equals `[Order-Linked Successful Payment] - [Refunded Payment Amount]`, matching `core_kpis.sql` Queries 04, 05, and 09 identically.
4. **Reconciliation Grain Distinction:** `Reconciliation Issue Count` counts issue instances (`COUNTROWS(FactReconciliation)`), while `Distinct Affected Orders` counts unique order keys (`DISTINCTCOUNT(FactReconciliation[order_id])`, excluding blank orphan rows).
5. **Division Safety:** All ratios use `DIVIDE(..., ..., 0)`.

---

## Complete Central DAX Measures Table (`_Measures`)

### 1. Order & Channel KPIs
```dax
Total Orders =
DISTINCTCOUNT(FactOrders[order_id])

Website Orders =
CALCULATE(
    [Total Orders],
    DimSource[source_system] = "website"
)

Mobile Orders =
CALCULATE(
    [Total Orders],
    DimSource[source_system] = "mobile"
)

Cancelled Orders =
CALCULATE(
    [Total Orders],
    DimOrderStatus[order_status] = "cancelled"
)

Delivered Orders =
CALCULATE(
    [Total Orders],
    DimOrderStatus[order_status] = "delivered"
)

Returned Orders =
CALCULATE(
    [Total Orders],
    DimOrderStatus[order_status] = "returned"
)

Cancellation Rate =
DIVIDE([Cancelled Orders], [Total Orders], 0)

Order Delivery Rate =
DIVIDE([Delivered Orders], [Total Orders], 0)
```

### 2. Revenue, Order Value & Product Metrics
```dax
Gross Order Value =
SUM(FactOrderItems[line_amount])

Active Order Value =
SUM(FactOrderItems[active_line_amount])

Total Units Sold =
SUM(FactOrderItems[quantity])

Average Order Value =
DIVIDE([Gross Order Value], [Total Orders], 0)

Revenue by Category =
[Gross Order Value]

Category Revenue Share % =
DIVIDE(
    [Revenue by Category],
    CALCULATE([Gross Order Value], ALLSELECTED(DimProduct)),
    0
)

Revenue by Source System =
[Net Paid Revenue]
```

### 3. Payment & Date Intelligence Metrics
```dax
Successful Payment Amount =
CALCULATE(
    SUM(FactPayments[payment_amount]),
    FactPayments[payment_status] = "successful"
)

Order-Linked Successful Payment =
CALCULATE(
    SUM(FactPayments[payment_amount]),
    FactPayments[payment_status] = "successful",
    FactPayments[is_orphan_payment] = 0
)

Refunded Payment Amount =
CALCULATE(
    SUM(FactPayments[payment_amount]),
    FactPayments[payment_status] = "refunded"
)

Net Paid Revenue =
[Order-Linked Successful Payment] - [Refunded Payment Amount]

Failed Payments =
CALCULATE(
    COUNTROWS(FactPayments),
    FactPayments[payment_status] = "failed"
)

Failed Payment Amount =
COALESCE(
    CALCULATE(
        SUM(FactPayments[payment_amount]),
        FactPayments[payment_status] = "failed"
    ),
    0
)

Successful Payment Rate =
DIVIDE(
    CALCULATE(
        COUNTROWS(FactPayments),
        FactPayments[payment_status] = "successful"
    ),
    COUNTROWS(FactPayments),
    0
)

Revenue by Month =
VAR CurrentMonth = MAX(DimDate[month_year])
RETURN
CALCULATE(
    [Net Paid Revenue],
    REMOVEFILTERS(DimDate),
    DimDate[month_year] = CurrentMonth
)

Previous Month Net Revenue =
CALCULATE(
    [Net Paid Revenue],
    DATEADD(DimDate[full_date], -1, MONTH)
)

MoM Net Revenue Change % =
VAR PrevRev = [Previous Month Net Revenue]
RETURN
DIVIDE([Net Paid Revenue] - PrevRev, PrevRev, BLANK())

Successful Payments (By Payment Date) =
CALCULATE(
    [Successful Payment Amount],
    USERELATIONSHIP(FactPayments[payment_date_key], DimDate[date_key])
)
```

### 4. Customer Intelligence Metrics
```dax
Unique Customers =
CALCULATE(
    DISTINCTCOUNT(FactOrders[customer_id]),
    NOT ISBLANK(FactOrders[customer_id])
)

Repeat Customers =
COUNTROWS(
    FILTER(
        VALUES(DimCustomer[customer_key]),
        DimCustomer[customer_key] <> "UNKNOWN"
            && CALCULATE(DISTINCTCOUNT(FactOrders[order_id])) > 1
    )
)

New Customers =
COUNTROWS(
    FILTER(
        VALUES(DimCustomer[customer_key]),
        DimCustomer[customer_key] <> "UNKNOWN"
            && CALCULATE(DISTINCTCOUNT(FactOrders[order_id])) = 1
    )
)

Orders Per Customer =
DIVIDE(
    CALCULATE([Total Orders], DimCustomer[is_known_customer] = 1),
    [Unique Customers],
    0
)

Average Customer Purchase Value =
DIVIDE(
    CALCULATE([Gross Order Value], DimCustomer[is_known_customer] = 1),
    [Unique Customers],
    0
)
```

### 5. Fulfillment & Delivery Metrics
```dax
Pending Deliveries =
CALCULATE(
    COUNTROWS(FactDeliveries),
    FactDeliveries[delivery_status] IN { "pending", "dispatched", "in_transit" }
)

Delivery Completion Rate =
DIVIDE(
    CALCULATE(
        COUNTROWS(FactDeliveries),
        FactDeliveries[delivery_status] = "delivered"
    ),
    COUNTROWS(FactDeliveries),
    0
)

Deliveries Completed (By Delivery Date) =
CALCULATE(
    COUNTROWS(FactDeliveries),
    FactDeliveries[delivery_status] = "delivered",
    USERELATIONSHIP(FactDeliveries[delivery_date_key], DimDate[date_key])
)
```

### 6. Order Reconciliation & Data Quality Control Metrics
```dax
Reconciliation Issue Count =
COUNTROWS(FactReconciliation)

Distinct Affected Orders =
CALCULATE(
    DISTINCTCOUNT(FactReconciliation[order_id]),
    NOT ISBLANK(FactReconciliation[order_id])
)

Missing Payment Orders =
CALCULATE(
    COUNTROWS(FactReconciliation),
    FactReconciliation[issue_type] = "ORDER_WITHOUT_PAYMENT"
)

Orphan Payments Count =
CALCULATE(
    COUNTROWS(FactReconciliation),
    FactReconciliation[issue_type] = "PAYMENT_WITHOUT_ORDER"
)

Payment Mismatch Count =
CALCULATE(
    COUNTROWS(FactReconciliation),
    FactReconciliation[issue_type] = "PAYMENT_AMOUNT_MISMATCH"
)

Cancelled Paid Orders =
CALCULATE(
    COUNTROWS(FactReconciliation),
    FactReconciliation[issue_type] = "CANCELLED_WITH_SUCCESSFUL_PAYMENT"
)

Paid Without Delivery =
CALCULATE(
    COUNTROWS(FactReconciliation),
    FactReconciliation[issue_type] = "PAID_WITHOUT_DELIVERY"
)

Cancelled Delivered Count =
CALCULATE(
    COUNTROWS(FactReconciliation),
    FactReconciliation[issue_type] = "CANCELLED_ORDER_MARKED_DELIVERED"
)

Total Payment Difference (Abs INR) =
SUM(FactReconciliation[abs_difference_amount])
```
