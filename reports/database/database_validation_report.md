# ShopSphere MySQL Database Validation Report

- **Host / Port:** `127.0.0.1:3308` (Container port `3306`)
- **Database:** `ShopSphere_Ecommerce_DB`
- **Staging Schema:** `ShopSphere_Staging`

## Loaded Table Record Counts
| Table | Loaded Rows |
|---|---:|
| `Customers` | 25 |
| `Products` | 12 |
| `Orders` | 70 |
| `Order_Items` | 70 |
| `Payments` | 69 |
| `Deliveries` | 69 |

## Validation Checks
| Check | Status | Detail |
|---|---|---|
| `core_six_tables_exist` | **PASS** | `tables=['Customers', 'Deliveries', 'Order_Items', 'Orders', 'Payments', 'Products']` |
| `columns_Customers` | **PASS** | `missing=none` |
| `columns_Products` | **PASS** | `missing=none` |
| `columns_Orders` | **PASS** | `missing=none` |
| `columns_Order_Items` | **PASS** | `missing=none` |
| `columns_Payments` | **PASS** | `missing=none` |
| `columns_Deliveries` | **PASS** | `missing=none` |
| `pk_Customers` | **PASS** | `pk_count=1` |
| `pk_Products` | **PASS** | `pk_count=1` |
| `pk_Orders` | **PASS** | `pk_count=1` |
| `pk_Order_Items` | **PASS** | `pk_count=1` |
| `pk_Payments` | **PASS** | `pk_count=1` |
| `pk_Deliveries` | **PASS** | `pk_count=1` |
| `foreign_keys_declared` | **PASS** | `fk_count=5` |
| `count_Customers` | **PASS** | `actual=25, expected=25` |
| `count_Products` | **PASS** | `actual=12, expected=12` |
| `count_Orders` | **PASS** | `actual=70, expected=70` |
| `count_Order_Items` | **PASS** | `actual=70, expected=70` |
| `count_Payments` | **PASS** | `actual=69, expected=69` |
| `count_Deliveries` | **PASS** | `actual=69, expected=69` |
| `validate_foreign_keys.sql:orders_missing_customer_master` | **PASS** | `violations=0` |
| `validate_foreign_keys.sql:order_items_missing_order` | **PASS** | `violations=0` |
| `validate_foreign_keys.sql:order_items_missing_product_master` | **PASS** | `violations=0` |
| `validate_foreign_keys.sql:payments_missing_order_master` | **PASS** | `violations=0` |
| `validate_foreign_keys.sql:deliveries_missing_order_master` | **PASS** | `violations=0` |
| `validate_duplicates.sql:Customers.customer_id` | **PASS** | `violations=0` |
| `validate_duplicates.sql:Products.product_id` | **PASS** | `violations=0` |
| `validate_duplicates.sql:Orders.order_id` | **PASS** | `violations=0` |
| `validate_duplicates.sql:Orders.(source_system,source_order_id)` | **PASS** | `violations=0` |
| `validate_duplicates.sql:Order_Items.order_item_id` | **PASS** | `violations=0` |
| `validate_duplicates.sql:Payments.payment_id` | **PASS** | `violations=0` |
| `validate_duplicates.sql:Deliveries.delivery_id` | **PASS** | `violations=0` |
| `line_amount_formula_match` | **PASS** | `mismatches=0` |
| `order_total_matches_items` | **PASS** | `mismatches=0` |
| `payment_mismatches_preserved` | **PASS** | `preserved=2` |
| `source_system_split` | **PASS** | `split={'website': 40, 'mobile': 30}` |
| `nullable_fk_preservation` | **PASS** | `null_cust_orders=2, null_prod_items=2, orphan_pay=1, orphan_delv=1` |
| `core_analytics_16_queries` | **PASS** | `executed=16` |
