# ShopSphere Power BI Star Schema Data Model

## 1. Architectural Rationale (Anti-Fan-Out Design)
Joining `Orders`, `Order_Items`, `Payments`, and `Deliveries` into a single flat table causes row multiplication whenever an order has multiple items, payments, or delivery attempts, inflating order counts and revenue totals. To eliminate fan-out completely, the reporting layer uses a **Galaxy / Multi-Fact Star Schema** served by MySQL 8.0 reporting views (`sql/bi/star_schema_views.sql`) while keeping all six original core tables (`Customers`, `Products`, `Orders`, `Order_Items`, `Payments`, `Deliveries`) completely unchanged.

```mermaid
erDiagram
    DimDate ||--o{ FactOrders : "date_key -> order_date_key (Active)"
    DimDate ||--o{ FactOrderItems : "date_key -> order_date_key (Active)"
    DimDate ||--o{ FactPayments : "date_key -> order_date_key (Active) / payment_date_key (Inactive)"
    DimDate ||--o{ FactDeliveries : "date_key -> order_date_key (Active) / delivery_date_key (Inactive)"
    DimDate ||--o{ FactReconciliation : "date_key -> order_date_key (Active)"

    DimCustomer ||--o{ FactOrders : "customer_key"
    DimCustomer ||--o{ FactOrderItems : "customer_key"
    DimCustomer ||--o{ FactPayments : "customer_key"
    DimCustomer ||--o{ FactDeliveries : "customer_key"
    DimCustomer ||--o{ FactReconciliation : "customer_key"

    DimProduct ||--o{ FactOrderItems : "product_key"

    DimSource ||--o{ FactOrders : "source_system"
    DimSource ||--o{ FactOrderItems : "source_system"
    DimSource ||--o{ FactPayments : "source_system"
    DimSource ||--o{ FactDeliveries : "source_system"
    DimSource ||--o{ FactReconciliation : "source_system"

    DimOrderStatus ||--o{ FactOrders : "order_status"
    DimOrderStatus ||--o{ FactOrderItems : "order_status"
    DimOrderStatus ||--o{ FactPayments : "order_status"
    DimOrderStatus ||--o{ FactDeliveries : "order_status"
    DimOrderStatus ||--o{ FactReconciliation : "order_status"
```

---

## 2. Dimension Tables (Conformed Dimensions)
| Power BI Table | MySQL Source View | Rows | Primary Key | Notes |
|---|---|---:|---|---|
| `DimDate` | `vw_bi_dim_date` | 105 | `date_key` | Continuous daily calendar (`2026-01-05` to `2026-04-19`) covering order, payment, dispatch, and delivery dates |
| `DimCustomer` | `vw_bi_dim_customer` | 26 | `customer_key` | 25 canonical customers + 1 explicit `UNKNOWN` surrogate row for unmatched customer orders (`WEB-WEB1011`, `MOB-MOB2011`) |
| `DimProduct` | `vw_bi_dim_product` | 13 | `product_key` | 12 canonical products + 1 explicit `UNKNOWN` surrogate row for unmapped products (`WEB-WEB1012`, `MOB-MOB2012`) + configurable `stock_risk` (`stock_quantity <= 5` or `NULL`) |
| `DimSource` | `vw_bi_dim_source` | 3 | `source_system` | `website`, `mobile`, `unknown` |
| `DimOrderStatus` | `vw_bi_dim_order_status` | 9 | `order_status` | Conformed order statuses (`placed`, `pending`, `confirmed`, `processing`, `shipped`, `delivered`, `returned`, `cancelled`, `NO_ORDER_RECORD`) |

---

## 3. Fact Tables (Strict Grain Isolation)
| Power BI Table | MySQL Source View | Rows | Grain | Key Columns |
|---|---|---:|---|---|
| `FactOrders` | `vw_bi_fact_orders` | 70 | 1 row per order | `order_id`, `order_date_key`, `customer_key`, `source_system`, `order_status`, `gross_order_value_inr`, `net_paid_revenue_inr` |
| `FactOrderItems` | `vw_bi_fact_order_items` | 70 | 1 row per order line | `order_item_id`, `order_id`, `order_date_key`, `product_key`, `customer_key`, `quantity`, `unit_price`, `line_amount` |
| `FactPayments` | `vw_bi_fact_payments` | 69 | 1 row per payment transaction | `payment_id`, `order_id`, `order_date_key`, `payment_date_key`, `payment_method`, `payment_amount`, `payment_status`, `is_orphan_payment` |
| `FactDeliveries` | `vw_bi_fact_deliveries` | 69 | 1 row per delivery record | `delivery_id`, `order_id`, `order_date_key`, `delivery_date_key`, `courier_partner`, `delivery_status`, `is_orphan_delivery`, `is_chronology_invalid` |
| `FactReconciliation` | `vw_bi_fact_reconciliation` | 30 | 1 row per reconciliation issue | `issue_id`, `order_id`, `order_date_key`, `customer_key`, `source_system`, `issue_type`, `severity`, `expected_amount`, `actual_payment_amount`, `difference_amount` |

---

## 4. Relationship Design & Role-Playing Dates
1. **Strict `One-to-Many (1:*)` Single-Direction Filtering:** All 23 relationships filter from Dimensions (`1`) to Facts (`*`). Zero bidirectional or many-to-many relationships are used.
2. **Zero Fact-to-Fact Joins:** Facts never directly filter one another, preventing item/payment/delivery multiplication.
3. **Role-Playing `DimDate` Relationships:**
   - **Active:** `DimDate[date_key]` -> `order_date_key` on all 5 Fact tables (supports unified global `Order Date` slicing).
   - **Inactive (`USERELATIONSHIP`):**
     - `DimDate[date_key]` -> `FactPayments[payment_date_key]` (activated by `[Successful Payments (By Payment Date)]`).
     - `DimDate[date_key]` -> `FactDeliveries[delivery_date_key]` (activated by `[Deliveries Completed (By Delivery Date)]`).
4. **Central Measures Table:** `_Measures` holds all 33 standardized DAX measures formatted in `INR` (`₹#,##0.00`), integers, and percentages.
