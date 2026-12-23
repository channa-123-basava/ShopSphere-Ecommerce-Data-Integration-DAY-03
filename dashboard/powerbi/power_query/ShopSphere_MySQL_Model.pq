// =============================================================================
// ShopSphere Power Query M Scripts — MySQL 8.0 Star Schema Import Queries
// Target Server: 127.0.0.1:3308 | Database: ShopSphere_Ecommerce_DB
// Mode: Import (recommended for deterministic hackathon analytical dataset)
// Security: Zero hardcoded credentials; Power BI prompts for MySQL credentials
//           securely via the native MySQL credential store.
// Prerequisite: MySQL Connector/NET (MySql.Data.MySqlClient) installed on host.
// =============================================================================

// Parameter 1: DbServer
"127.0.0.1:3308" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]

// Parameter 2: DbName
"ShopSphere_Ecommerce_DB" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]

// -----------------------------------------------------------------------------
// 1. DimDate (vw_bi_dim_date)
// -----------------------------------------------------------------------------
let
    Source = MySQL.Database(DbServer, DbName, [ReturnSingleDatabase=true]),
    ViewData = Source{[Schema=DbName, Item="vw_bi_dim_date"]}[Data],
    Typed = Table.TransformColumnTypes(ViewData, {
        {"date_key", Int64.Type},
        {"full_date", type date},
        {"day", Int64.Type},
        {"month", Int64.Type},
        {"month_short", type text},
        {"month_name", type text},
        {"month_year", type text},
        {"month_year_label", type text},
        {"quarter", Int64.Type},
        {"quarter_year", type text},
        {"year", Int64.Type},
        {"day_of_week", Int64.Type},
        {"day_name", type text}
    })
in
    Typed

// -----------------------------------------------------------------------------
// 2. DimCustomer (vw_bi_dim_customer)
// -----------------------------------------------------------------------------
let
    Source = MySQL.Database(DbServer, DbName, [ReturnSingleDatabase=true]),
    ViewData = Source{[Schema=DbName, Item="vw_bi_dim_customer"]}[Data],
    Typed = Table.TransformColumnTypes(ViewData, {
        {"customer_key", type text},
        {"customer_id", type text},
        {"customer_name", type text},
        {"city", type text},
        {"registration_date", type date},
        {"lifetime_orders", Int64.Type},
        {"customer_segment", type text},
        {"is_known_customer", Int64.Type}
    })
in
    Typed

// -----------------------------------------------------------------------------
// 3. DimProduct (vw_bi_dim_product)
// -----------------------------------------------------------------------------
let
    Source = MySQL.Database(DbServer, DbName, [ReturnSingleDatabase=true]),
    ViewData = Source{[Schema=DbName, Item="vw_bi_dim_product"]}[Data],
    Typed = Table.TransformColumnTypes(ViewData, {
        {"product_key", type text},
        {"product_id", type text},
        {"product_name", type text},
        {"category", type text},
        {"brand", type text},
        {"unit_price", Currency.Type},
        {"stock_quantity", Int64.Type},
        {"stock_risk", type text},
        {"is_low_stock", Int64.Type},
        {"is_known_product", Int64.Type}
    })
in
    Typed

// -----------------------------------------------------------------------------
// 4. DimSource (vw_bi_dim_source)
// -----------------------------------------------------------------------------
let
    Source = MySQL.Database(DbServer, DbName, [ReturnSingleDatabase=true]),
    ViewData = Source{[Schema=DbName, Item="vw_bi_dim_source"]}[Data],
    Typed = Table.TransformColumnTypes(ViewData, {
        {"source_system", type text},
        {"source_label", type text},
        {"channel_type", type text},
        {"sort_order", Int64.Type}
    })
in
    Typed

// -----------------------------------------------------------------------------
// 5. DimOrderStatus (vw_bi_dim_order_status)
// -----------------------------------------------------------------------------
let
    Source = MySQL.Database(DbServer, DbName, [ReturnSingleDatabase=true]),
    ViewData = Source{[Schema=DbName, Item="vw_bi_dim_order_status"]}[Data],
    Typed = Table.TransformColumnTypes(ViewData, {
        {"order_status", type text},
        {"status_label", type text},
        {"status_group", type text},
        {"sort_order", Int64.Type}
    })
in
    Typed

// -----------------------------------------------------------------------------
// 6. FactOrders (vw_bi_fact_orders)
// -----------------------------------------------------------------------------
let
    Source = MySQL.Database(DbServer, DbName, [ReturnSingleDatabase=true]),
    ViewData = Source{[Schema=DbName, Item="vw_bi_fact_orders"]}[Data],
    Typed = Table.TransformColumnTypes(ViewData, {
        {"order_id", type text},
        {"source_order_id", type text},
        {"customer_id", type text},
        {"customer_key", type text},
        {"source_system", type text},
        {"order_date", type date},
        {"order_date_key", Int64.Type},
        {"order_status", type text},
        {"order_total_amount_inr", Currency.Type},
        {"gross_order_value_inr", Currency.Type},
        {"active_order_value_inr", Currency.Type},
        {"total_units", Int64.Type},
        {"successful_paid_inr", Currency.Type},
        {"refunded_inr", Currency.Type},
        {"net_paid_revenue_inr", Currency.Type},
        {"pending_payment_inr", Currency.Type},
        {"failed_txn_count", Int64.Type},
        {"payment_txn_count", Int64.Type},
        {"payment_statuses", type text},
        {"delivery_txn_count", Int64.Type},
        {"delivery_statuses", type text},
        {"has_payment_record", Int64.Type},
        {"has_delivery_record", Int64.Type}
    })
in
    Typed

// -----------------------------------------------------------------------------
// 7. FactOrderItems (vw_bi_fact_order_items)
// -----------------------------------------------------------------------------
let
    Source = MySQL.Database(DbServer, DbName, [ReturnSingleDatabase=true]),
    ViewData = Source{[Schema=DbName, Item="vw_bi_fact_order_items"]}[Data],
    Typed = Table.TransformColumnTypes(ViewData, {
        {"order_item_id", type text},
        {"order_id", type text},
        {"order_date", type date},
        {"order_date_key", Int64.Type},
        {"source_system", type text},
        {"customer_key", type text},
        {"product_id", type text},
        {"product_key", type text},
        {"order_status", type text},
        {"quantity", Int64.Type},
        {"unit_price", Currency.Type},
        {"line_amount", Currency.Type},
        {"active_line_amount", Currency.Type}
    })
in
    Typed

// -----------------------------------------------------------------------------
// 8. FactPayments (vw_bi_fact_payments)
// -----------------------------------------------------------------------------
let
    Source = MySQL.Database(DbServer, DbName, [ReturnSingleDatabase=true]),
    ViewData = Source{[Schema=DbName, Item="vw_bi_fact_payments"]}[Data],
    Typed = Table.TransformColumnTypes(ViewData, {
        {"payment_id", type text},
        {"order_id", type text},
        {"order_reference_raw", type text},
        {"source_system", type text},
        {"customer_key", type text},
        {"order_status", type text},
        {"order_date", type date},
        {"order_date_key", Int64.Type},
        {"payment_date", type date},
        {"payment_date_key", Int64.Type},
        {"payment_method", type text},
        {"payment_amount", Currency.Type},
        {"payment_status", type text},
        {"is_orphan_payment", Int64.Type}
    })
in
    Typed

// -----------------------------------------------------------------------------
// 9. FactDeliveries (vw_bi_fact_deliveries)
// -----------------------------------------------------------------------------
let
    Source = MySQL.Database(DbServer, DbName, [ReturnSingleDatabase=true]),
    ViewData = Source{[Schema=DbName, Item="vw_bi_fact_deliveries"]}[Data],
    Typed = Table.TransformColumnTypes(ViewData, {
        {"delivery_id", type text},
        {"order_id", type text},
        {"order_reference_raw", type text},
        {"source_system", type text},
        {"customer_key", type text},
        {"order_status", type text},
        {"order_date", type date},
        {"order_date_key", Int64.Type},
        {"courier_partner", type text},
        {"dispatch_date", type date},
        {"delivery_date", type date},
        {"delivery_date_key", Int64.Type},
        {"delivery_status", type text},
        {"is_orphan_delivery", Int64.Type},
        {"is_chronology_invalid", Int64.Type}
    })
in
    Typed

// -----------------------------------------------------------------------------
// 10. FactReconciliation (vw_bi_fact_reconciliation)
// -----------------------------------------------------------------------------
let
    Source = MySQL.Database(DbServer, DbName, [ReturnSingleDatabase=true]),
    ViewData = Source{[Schema=DbName, Item="vw_bi_fact_reconciliation"]}[Data],
    Typed = Table.TransformColumnTypes(ViewData, {
        {"issue_id", type text},
        {"order_id", type text},
        {"order_reference_raw", type text},
        {"source_system", type text},
        {"customer_key", type text},
        {"order_date", type date},
        {"order_date_key", Int64.Type},
        {"issue_type", type text},
        {"severity", type text},
        {"order_status", type text},
        {"payment_status", type text},
        {"delivery_status", type text},
        {"expected_amount", Currency.Type},
        {"actual_payment_amount", Currency.Type},
        {"difference_amount", Currency.Type},
        {"abs_difference_amount", Currency.Type},
        {"payment_id", type text},
        {"delivery_id", type text},
        {"recommended_action", type text}
    })
in
    Typed
