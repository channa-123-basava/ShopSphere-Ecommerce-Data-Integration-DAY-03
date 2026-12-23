"""Generate the complete maintainable Power BI Project (.pbip + TMDL + PBIR-Legacy) for ShopSphere."""

from __future__ import annotations

import json
import shutil
import uuid
from pathlib import Path

POWERBI_DIR = Path(__file__).resolve().parent
PROJECT_NAME = "ShopSphere_Executive_Dashboard"
SM_DIR = POWERBI_DIR / f"{PROJECT_NAME}.SemanticModel"
REP_DIR = POWERBI_DIR / f"{PROJECT_NAME}.Report"

# Deterministic UUID helper for clean git diffs across regenerations
def _uid(seed: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"shopsphere.powerbi.{seed}"))


def _m_mysql_view(view_name: str, type_pairs: list[tuple[str, str]]) -> str:
    casts = ",\n        ".join(f'{{"{col}", {m_type}}}' for col, m_type in type_pairs)
    return (
        "let\n"
        '    Source = MySQL.Database(DbServer, DbName, [ReturnSingleDatabase=true]),\n'
        f'    ViewData = Source{{[Schema=DbName, Item="{view_name}"]}}[Data],\n'
        "    Typed = Table.TransformColumnTypes(ViewData, {\n"
        f"        {casts}\n"
        "    })\n"
        "in\n"
        "    Typed"
    )


def _format_tmdl_table(
    table_name: str,
    columns: list[dict],
    m_source: str,
    measures: list[dict] | None = None,
    data_category: str | None = None,
    is_hidden_table: bool = False,
) -> str:
    lines = [f"table {table_name}"]
    if is_hidden_table:
        lines.append("\tisHidden")
    if data_category:
        lines.append(f"\tdataCategory: {data_category}")
    lines.append(f"\tlineageTag: {_uid('table.' + table_name)}")
    lines.append("")

    for m in measures or []:
        mname = m["name"]
        quoted = f"'{mname}'" if (" " in mname or "%" in mname or "(" in mname or "-" in mname) else mname
        expr = m["expression"].strip()
        if "\n" in expr:
            lines.append(f"\tmeasure {quoted} =")
            for eline in expr.splitlines():
                lines.append(f"\t\t{eline}")
        else:
            lines.append(f"\tmeasure {quoted} = {expr}")
        if m.get("formatString"):
            lines.append(f"\t\tformatString: {m['formatString']}")
        if m.get("displayFolder"):
            lines.append(f"\t\tdisplayFolder: {m['displayFolder']}")
        if m.get("description"):
            lines.append(f"\t\tdescription: {m['description']}")
        lines.append(f"\t\tlineageTag: {_uid('measure.' + table_name + '.' + mname)}")
        lines.append("")

    for col in columns:
        cname = col["name"]
        lines.append(f"\tcolumn {cname}")
        lines.append(f"\t\tdataType: {col['dataType']}")
        if col.get("isHidden"):
            lines.append("\t\tisHidden")
        if col.get("isKey"):
            lines.append("\t\tisKey")
        if col.get("formatString"):
            lines.append(f"\t\tformatString: {col['formatString']}")
        if col.get("dataCategory"):
            lines.append(f"\t\tdataCategory: {col['dataCategory']}")
        if col.get("sortByColumn"):
            lines.append(f"\t\tsortByColumn: {col['sortByColumn']}")
        lines.append(f"\t\tsummarizeBy: {col.get('summarizeBy', 'none')}")
        lines.append(f"\t\tsourceColumn: {cname}")
        lines.append(f"\t\tlineageTag: {_uid('col.' + table_name + '.' + cname)}")
        lines.append("")

    lines.append(f"\tpartition {table_name} = m")
    lines.append("\t\tmode: import")
    lines.append("\t\tsource =")
    for mline in m_source.splitlines():
        lines.append(f"\t\t\t{mline}")
    lines.append("")
    return "\n".join(lines)


def build_semantic_model() -> None:
    def_dir = SM_DIR / "definition"
    tables_dir = def_dir / "tables"
    tables_dir.mkdir(parents=True, exist_ok=True)

    (SM_DIR / ".platform").write_text(
        json.dumps(
            {
                "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.1.0/schema.json",
                "metadata": {"type": "SemanticModel", "displayName": PROJECT_NAME},
                "config": {"version": "2.0", "logicalId": _uid("platform.sm")},
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    (SM_DIR / "definition.pbism").write_text(
        json.dumps(
            {
                "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
                "version": "4.2",
                "settings": {},
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    (def_dir / "database.tmdl").write_text("database\n\tcompatibilityLevel: 1600\n", encoding="utf-8")

    table_names = [
        "DimDate",
        "DimCustomer",
        "DimProduct",
        "DimSource",
        "DimOrderStatus",
        "FactOrders",
        "FactOrderItems",
        "FactPayments",
        "FactDeliveries",
        "FactReconciliation",
        "_Measures",
    ]
    model_lines = [
        "model Model",
        "\tculture: en-IN",
        "\tdefaultPowerBIDataSourceVersion: powerBI_V3",
        "\tsourceQueryCulture: en-IN",
        "\tdataAccessOptions",
        "\t\tlegacyRedirects",
        "\t\treturnErrorValuesAsNull",
        "",
    ] + [f"ref table {t}" for t in table_names] + ["", "ref cultureInfo en-IN", ""]
    (def_dir / "model.tmdl").write_text("\n".join(model_lines), encoding="utf-8")

    (def_dir / "expressions.tmdl").write_text(
        f'expression DbServer = "127.0.0.1:3308" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n'
        f"\tlineageTag: {_uid('param.DbServer')}\n\n"
        f'expression DbName = "ShopSphere_Ecommerce_DB" meta [IsParameterQuery=true, Type="Text", IsParameterQueryRequired=true]\n'
        f"\tlineageTag: {_uid('param.DbName')}\n",
        encoding="utf-8",
    )

    rels = [
        # Role-playing Date relationships (Order Date active; Payment/Delivery Date inactive)
        ("DimDate_FactOrders", "FactOrders.order_date_key", "DimDate.date_key", True),
        ("DimDate_FactOrderItems", "FactOrderItems.order_date_key", "DimDate.date_key", True),
        ("DimDate_FactPayments_Order", "FactPayments.order_date_key", "DimDate.date_key", True),
        ("DimDate_FactPayments_Pay", "FactPayments.payment_date_key", "DimDate.date_key", False),
        ("DimDate_FactDeliveries_Order", "FactDeliveries.order_date_key", "DimDate.date_key", True),
        ("DimDate_FactDeliveries_Delv", "FactDeliveries.delivery_date_key", "DimDate.date_key", False),
        ("DimDate_FactReconciliation", "FactReconciliation.order_date_key", "DimDate.date_key", True),
        # Customer relationships
        ("DimCustomer_FactOrders", "FactOrders.customer_key", "DimCustomer.customer_key", True),
        ("DimCustomer_FactOrderItems", "FactOrderItems.customer_key", "DimCustomer.customer_key", True),
        ("DimCustomer_FactPayments", "FactPayments.customer_key", "DimCustomer.customer_key", True),
        ("DimCustomer_FactDeliveries", "FactDeliveries.customer_key", "DimCustomer.customer_key", True),
        ("DimCustomer_FactReconciliation", "FactReconciliation.customer_key", "DimCustomer.customer_key", True),
        # Product relationship
        ("DimProduct_FactOrderItems", "FactOrderItems.product_key", "DimProduct.product_key", True),
        # Source system relationships
        ("DimSource_FactOrders", "FactOrders.source_system", "DimSource.source_system", True),
        ("DimSource_FactOrderItems", "FactOrderItems.source_system", "DimSource.source_system", True),
        ("DimSource_FactPayments", "FactPayments.source_system", "DimSource.source_system", True),
        ("DimSource_FactDeliveries", "FactDeliveries.source_system", "DimSource.source_system", True),
        ("DimSource_FactReconciliation", "FactReconciliation.source_system", "DimSource.source_system", True),
        # Order status relationships
        ("DimOrderStatus_FactOrders", "FactOrders.order_status", "DimOrderStatus.order_status", True),
        ("DimOrderStatus_FactOrderItems", "FactOrderItems.order_status", "DimOrderStatus.order_status", True),
        ("DimOrderStatus_FactPayments", "FactPayments.order_status", "DimOrderStatus.order_status", True),
        ("DimOrderStatus_FactDeliveries", "FactDeliveries.order_status", "DimOrderStatus.order_status", True),
        ("DimOrderStatus_FactReconciliation", "FactReconciliation.order_status", "DimOrderStatus.order_status", True),
    ]
    rel_lines = []
    for rkey, fcol, tcol, active in rels:
        rel_lines.append(f"relationship {_uid('rel.' + rkey)}")
        if not active:
            rel_lines.append("\tisActive: false")
        rel_lines.append(f"\tfromColumn: {fcol}")
        rel_lines.append(f"\ttoColumn: {tcol}")
        rel_lines.append("")
    (def_dir / "relationships.tmdl").write_text("\n".join(rel_lines), encoding="utf-8")

    # Table definitions
    tables_spec = [
        (
            "DimDate",
            "vw_bi_dim_date",
            "Time",
            [
                {"name": "date_key", "dataType": "int64", "isKey": True},
                {"name": "full_date", "dataType": "dateTime", "formatString": "dd-mmm-yyyy"},
                {"name": "day", "dataType": "int64"},
                {"name": "month", "dataType": "int64"},
                {"name": "month_short", "dataType": "string", "sortByColumn": "month"},
                {"name": "month_name", "dataType": "string", "sortByColumn": "month"},
                {"name": "month_year", "dataType": "string"},
                {"name": "month_year_label", "dataType": "string", "sortByColumn": "month_year"},
                {"name": "quarter", "dataType": "int64"},
                {"name": "quarter_year", "dataType": "string"},
                {"name": "year", "dataType": "int64"},
                {"name": "day_of_week", "dataType": "int64"},
                {"name": "day_name", "dataType": "string", "sortByColumn": "day_of_week"},
            ],
            [
                ("date_key", "Int64.Type"),
                ("full_date", "type date"),
                ("day", "Int64.Type"),
                ("month", "Int64.Type"),
                ("month_short", "type text"),
                ("month_name", "type text"),
                ("month_year", "type text"),
                ("month_year_label", "type text"),
                ("quarter", "Int64.Type"),
                ("quarter_year", "type text"),
                ("year", "Int64.Type"),
                ("day_of_week", "Int64.Type"),
                ("day_name", "type text"),
            ],
        ),
        (
            "DimCustomer",
            "vw_bi_dim_customer",
            None,
            [
                {"name": "customer_key", "dataType": "string", "isKey": True},
                {"name": "customer_id", "dataType": "string"},
                {"name": "customer_name", "dataType": "string"},
                {"name": "city", "dataType": "string", "dataCategory": "City"},
                {"name": "registration_date", "dataType": "dateTime", "formatString": "dd-mmm-yyyy"},
                {"name": "lifetime_orders", "dataType": "int64"},
                {"name": "customer_segment", "dataType": "string"},
                {"name": "is_known_customer", "dataType": "int64"},
            ],
            [
                ("customer_key", "type text"),
                ("customer_id", "type text"),
                ("customer_name", "type text"),
                ("city", "type text"),
                ("registration_date", "type date"),
                ("lifetime_orders", "Int64.Type"),
                ("customer_segment", "type text"),
                ("is_known_customer", "Int64.Type"),
            ],
        ),
        (
            "DimProduct",
            "vw_bi_dim_product",
            None,
            [
                {"name": "product_key", "dataType": "string", "isKey": True},
                {"name": "product_id", "dataType": "string"},
                {"name": "product_name", "dataType": "string"},
                {"name": "category", "dataType": "string"},
                {"name": "brand", "dataType": "string"},
                {"name": "unit_price", "dataType": "decimal", "formatString": '"₹"#,##0.00'},
                {"name": "stock_quantity", "dataType": "int64"},
                {"name": "stock_risk", "dataType": "string"},
                {"name": "is_low_stock", "dataType": "int64"},
                {"name": "is_known_product", "dataType": "int64"},
            ],
            [
                ("product_key", "type text"),
                ("product_id", "type text"),
                ("product_name", "type text"),
                ("category", "type text"),
                ("brand", "type text"),
                ("unit_price", "Currency.Type"),
                ("stock_quantity", "Int64.Type"),
                ("stock_risk", "type text"),
                ("is_low_stock", "Int64.Type"),
                ("is_known_product", "Int64.Type"),
            ],
        ),
        (
            "DimSource",
            "vw_bi_dim_source",
            None,
            [
                {"name": "source_system", "dataType": "string", "isKey": True},
                {"name": "source_label", "dataType": "string", "sortByColumn": "sort_order"},
                {"name": "channel_type", "dataType": "string"},
                {"name": "sort_order", "dataType": "int64"},
            ],
            [
                ("source_system", "type text"),
                ("source_label", "type text"),
                ("channel_type", "type text"),
                ("sort_order", "Int64.Type"),
            ],
        ),
        (
            "DimOrderStatus",
            "vw_bi_dim_order_status",
            None,
            [
                {"name": "order_status", "dataType": "string", "isKey": True},
                {"name": "status_label", "dataType": "string", "sortByColumn": "sort_order"},
                {"name": "status_group", "dataType": "string"},
                {"name": "sort_order", "dataType": "int64"},
            ],
            [
                ("order_status", "type text"),
                ("status_label", "type text"),
                ("status_group", "type text"),
                ("sort_order", "Int64.Type"),
            ],
        ),
        (
            "FactOrders",
            "vw_bi_fact_orders",
            None,
            [
                {"name": "order_id", "dataType": "string"},
                {"name": "source_order_id", "dataType": "string"},
                {"name": "customer_id", "dataType": "string"},
                {"name": "customer_key", "dataType": "string"},
                {"name": "source_system", "dataType": "string"},
                {"name": "order_date", "dataType": "dateTime", "formatString": "dd-mmm-yyyy"},
                {"name": "order_date_key", "dataType": "int64"},
                {"name": "order_status", "dataType": "string"},
                {"name": "order_total_amount_inr", "dataType": "decimal", "formatString": '"₹"#,##0.00'},
                {"name": "gross_order_value_inr", "dataType": "decimal", "formatString": '"₹"#,##0.00'},
                {"name": "active_order_value_inr", "dataType": "decimal", "formatString": '"₹"#,##0.00'},
                {"name": "total_units", "dataType": "int64"},
                {"name": "successful_paid_inr", "dataType": "decimal", "formatString": '"₹"#,##0.00'},
                {"name": "refunded_inr", "dataType": "decimal", "formatString": '"₹"#,##0.00'},
                {"name": "net_paid_revenue_inr", "dataType": "decimal", "formatString": '"₹"#,##0.00'},
                {"name": "pending_payment_inr", "dataType": "decimal", "formatString": '"₹"#,##0.00'},
                {"name": "failed_txn_count", "dataType": "int64"},
                {"name": "payment_txn_count", "dataType": "int64"},
                {"name": "payment_statuses", "dataType": "string"},
                {"name": "delivery_txn_count", "dataType": "int64"},
                {"name": "delivery_statuses", "dataType": "string"},
                {"name": "has_payment_record", "dataType": "int64"},
                {"name": "has_delivery_record", "dataType": "int64"},
            ],
            [
                ("order_id", "type text"),
                ("source_order_id", "type text"),
                ("customer_id", "type text"),
                ("customer_key", "type text"),
                ("source_system", "type text"),
                ("order_date", "type date"),
                ("order_date_key", "Int64.Type"),
                ("order_status", "type text"),
                ("order_total_amount_inr", "Currency.Type"),
                ("gross_order_value_inr", "Currency.Type"),
                ("active_order_value_inr", "Currency.Type"),
                ("total_units", "Int64.Type"),
                ("successful_paid_inr", "Currency.Type"),
                ("refunded_inr", "Currency.Type"),
                ("net_paid_revenue_inr", "Currency.Type"),
                ("pending_payment_inr", "Currency.Type"),
                ("failed_txn_count", "Int64.Type"),
                ("payment_txn_count", "Int64.Type"),
                ("payment_statuses", "type text"),
                ("delivery_txn_count", "Int64.Type"),
                ("delivery_statuses", "type text"),
                ("has_payment_record", "Int64.Type"),
                ("has_delivery_record", "Int64.Type"),
            ],
        ),
        (
            "FactOrderItems",
            "vw_bi_fact_order_items",
            None,
            [
                {"name": "order_item_id", "dataType": "string"},
                {"name": "order_id", "dataType": "string"},
                {"name": "order_date", "dataType": "dateTime", "formatString": "dd-mmm-yyyy"},
                {"name": "order_date_key", "dataType": "int64"},
                {"name": "source_system", "dataType": "string"},
                {"name": "customer_key", "dataType": "string"},
                {"name": "product_id", "dataType": "string"},
                {"name": "product_key", "dataType": "string"},
                {"name": "order_status", "dataType": "string"},
                {"name": "quantity", "dataType": "int64"},
                {"name": "unit_price", "dataType": "decimal", "formatString": '"₹"#,##0.00'},
                {"name": "line_amount", "dataType": "decimal", "formatString": '"₹"#,##0.00'},
                {"name": "active_line_amount", "dataType": "decimal", "formatString": '"₹"#,##0.00'},
            ],
            [
                ("order_item_id", "type text"),
                ("order_id", "type text"),
                ("order_date", "type date"),
                ("order_date_key", "Int64.Type"),
                ("source_system", "type text"),
                ("customer_key", "type text"),
                ("product_id", "type text"),
                ("product_key", "type text"),
                ("order_status", "type text"),
                ("quantity", "Int64.Type"),
                ("unit_price", "Currency.Type"),
                ("line_amount", "Currency.Type"),
                ("active_line_amount", "Currency.Type"),
            ],
        ),
        (
            "FactPayments",
            "vw_bi_fact_payments",
            None,
            [
                {"name": "payment_id", "dataType": "string"},
                {"name": "order_id", "dataType": "string"},
                {"name": "order_reference_raw", "dataType": "string"},
                {"name": "source_system", "dataType": "string"},
                {"name": "customer_key", "dataType": "string"},
                {"name": "order_status", "dataType": "string"},
                {"name": "order_date", "dataType": "dateTime", "formatString": "dd-mmm-yyyy"},
                {"name": "order_date_key", "dataType": "int64"},
                {"name": "payment_date", "dataType": "dateTime", "formatString": "dd-mmm-yyyy"},
                {"name": "payment_date_key", "dataType": "int64"},
                {"name": "payment_method", "dataType": "string"},
                {"name": "payment_amount", "dataType": "decimal", "formatString": '"₹"#,##0.00'},
                {"name": "payment_status", "dataType": "string"},
                {"name": "is_orphan_payment", "dataType": "int64"},
            ],
            [
                ("payment_id", "type text"),
                ("order_id", "type text"),
                ("order_reference_raw", "type text"),
                ("source_system", "type text"),
                ("customer_key", "type text"),
                ("order_status", "type text"),
                ("order_date", "type date"),
                ("order_date_key", "Int64.Type"),
                ("payment_date", "type date"),
                ("payment_date_key", "Int64.Type"),
                ("payment_method", "type text"),
                ("payment_amount", "Currency.Type"),
                ("payment_status", "type text"),
                ("is_orphan_payment", "Int64.Type"),
            ],
        ),
        (
            "FactDeliveries",
            "vw_bi_fact_deliveries",
            None,
            [
                {"name": "delivery_id", "dataType": "string"},
                {"name": "order_id", "dataType": "string"},
                {"name": "order_reference_raw", "dataType": "string"},
                {"name": "source_system", "dataType": "string"},
                {"name": "customer_key", "dataType": "string"},
                {"name": "order_status", "dataType": "string"},
                {"name": "order_date", "dataType": "dateTime", "formatString": "dd-mmm-yyyy"},
                {"name": "order_date_key", "dataType": "int64"},
                {"name": "courier_partner", "dataType": "string"},
                {"name": "dispatch_date", "dataType": "dateTime", "formatString": "dd-mmm-yyyy"},
                {"name": "delivery_date", "dataType": "dateTime", "formatString": "dd-mmm-yyyy"},
                {"name": "delivery_date_key", "dataType": "int64"},
                {"name": "delivery_status", "dataType": "string"},
                {"name": "is_orphan_delivery", "dataType": "int64"},
                {"name": "is_chronology_invalid", "dataType": "int64"},
            ],
            [
                ("delivery_id", "type text"),
                ("order_id", "type text"),
                ("order_reference_raw", "type text"),
                ("source_system", "type text"),
                ("customer_key", "type text"),
                ("order_status", "type text"),
                ("order_date", "type date"),
                ("order_date_key", "Int64.Type"),
                ("courier_partner", "type text"),
                ("dispatch_date", "type date"),
                ("delivery_date", "type date"),
                ("delivery_date_key", "Int64.Type"),
                ("delivery_status", "type text"),
                ("is_orphan_delivery", "Int64.Type"),
                ("is_chronology_invalid", "Int64.Type"),
            ],
        ),
        (
            "FactReconciliation",
            "vw_bi_fact_reconciliation",
            None,
            [
                {"name": "issue_id", "dataType": "string"},
                {"name": "order_id", "dataType": "string"},
                {"name": "order_reference_raw", "dataType": "string"},
                {"name": "source_system", "dataType": "string"},
                {"name": "customer_key", "dataType": "string"},
                {"name": "order_date", "dataType": "dateTime", "formatString": "dd-mmm-yyyy"},
                {"name": "order_date_key", "dataType": "int64"},
                {"name": "issue_type", "dataType": "string"},
                {"name": "severity", "dataType": "string"},
                {"name": "order_status", "dataType": "string"},
                {"name": "payment_status", "dataType": "string"},
                {"name": "delivery_status", "dataType": "string"},
                {"name": "expected_amount", "dataType": "decimal", "formatString": '"₹"#,##0.00'},
                {"name": "actual_payment_amount", "dataType": "decimal", "formatString": '"₹"#,##0.00'},
                {"name": "difference_amount", "dataType": "decimal", "formatString": '"₹"#,##0.00'},
                {"name": "abs_difference_amount", "dataType": "decimal", "formatString": '"₹"#,##0.00'},
                {"name": "payment_id", "dataType": "string"},
                {"name": "delivery_id", "dataType": "string"},
                {"name": "recommended_action", "dataType": "string"},
            ],
            [
                ("issue_id", "type text"),
                ("order_id", "type text"),
                ("order_reference_raw", "type text"),
                ("source_system", "type text"),
                ("customer_key", "type text"),
                ("order_date", "type date"),
                ("order_date_key", "Int64.Type"),
                ("issue_type", "type text"),
                ("severity", "type text"),
                ("order_status", "type text"),
                ("payment_status", "type text"),
                ("delivery_status", "type text"),
                ("expected_amount", "Currency.Type"),
                ("actual_payment_amount", "Currency.Type"),
                ("difference_amount", "Currency.Type"),
                ("abs_difference_amount", "Currency.Type"),
                ("payment_id", "type text"),
                ("delivery_id", "type text"),
                ("recommended_action", "type text"),
            ],
        ),
    ]

    for tname, vw_name, dcat, cols, mtypes in tables_spec:
        tmdl = _format_tmdl_table(
            table_name=tname,
            columns=cols,
            m_source=_m_mysql_view(vw_name, mtypes),
            data_category=dcat,
        )
        (tables_dir / f"{tname}.tmdl").write_text(tmdl, encoding="utf-8")

    # Central _Measures table
    inr_fmt = '"₹"#,##0.00'
    int_fmt = "#,##0"
    pct_fmt = "0.00%"
    dec_fmt = "0.00"
    measures = [
        {"name": "Total Orders", "expression": "DISTINCTCOUNT(FactOrders[order_id])", "formatString": int_fmt, "displayFolder": "01 Orders"},
        {"name": "Website Orders", "expression": 'CALCULATE([Total Orders], DimSource[source_system] = "website")', "formatString": int_fmt, "displayFolder": "01 Orders"},
        {"name": "Mobile Orders", "expression": 'CALCULATE([Total Orders], DimSource[source_system] = "mobile")', "formatString": int_fmt, "displayFolder": "01 Orders"},
        {"name": "Cancelled Orders", "expression": 'CALCULATE([Total Orders], DimOrderStatus[order_status] = "cancelled")', "formatString": int_fmt, "displayFolder": "01 Orders"},
        {"name": "Delivered Orders", "expression": 'CALCULATE([Total Orders], DimOrderStatus[order_status] = "delivered")', "formatString": int_fmt, "displayFolder": "01 Orders"},
        {"name": "Returned Orders", "expression": 'CALCULATE([Total Orders], DimOrderStatus[order_status] = "returned")', "formatString": int_fmt, "displayFolder": "01 Orders"},
        {"name": "Cancellation Rate", "expression": "DIVIDE([Cancelled Orders], [Total Orders], 0)", "formatString": pct_fmt, "displayFolder": "01 Orders"},
        {"name": "Order Delivery Rate", "expression": "DIVIDE([Delivered Orders], [Total Orders], 0)", "formatString": pct_fmt, "displayFolder": "01 Orders"},
        {"name": "Gross Order Value", "expression": "SUM(FactOrderItems[line_amount])", "formatString": inr_fmt, "displayFolder": "02 Revenue"},
        {"name": "Active Order Value", "expression": "SUM(FactOrderItems[active_line_amount])", "formatString": inr_fmt, "displayFolder": "02 Revenue"},
        {"name": "Total Units Sold", "expression": "SUM(FactOrderItems[quantity])", "formatString": int_fmt, "displayFolder": "02 Revenue"},
        {"name": "Average Order Value", "expression": "DIVIDE([Gross Order Value], [Total Orders], 0)", "formatString": inr_fmt, "displayFolder": "02 Revenue"},
        {"name": "Revenue by Category", "expression": "[Gross Order Value]", "formatString": inr_fmt, "displayFolder": "02 Revenue"},
        {"name": "Category Revenue Share %", "expression": "DIVIDE([Revenue by Category], CALCULATE([Gross Order Value], ALLSELECTED(DimProduct)), 0)", "formatString": pct_fmt, "displayFolder": "02 Revenue"},
        {"name": "Revenue by Source System", "expression": "[Net Paid Revenue]", "formatString": inr_fmt, "displayFolder": "02 Revenue"},
        {"name": "Successful Payment Amount", "expression": 'CALCULATE(SUM(FactPayments[payment_amount]), FactPayments[payment_status] = "successful")', "formatString": inr_fmt, "displayFolder": "03 Payments"},
        {"name": "Order-Linked Successful Payment", "expression": 'CALCULATE(SUM(FactPayments[payment_amount]), FactPayments[payment_status] = "successful", FactPayments[is_orphan_payment] = 0)', "formatString": inr_fmt, "displayFolder": "03 Payments"},
        {"name": "Refunded Payment Amount", "expression": 'CALCULATE(SUM(FactPayments[payment_amount]), FactPayments[payment_status] = "refunded")', "formatString": inr_fmt, "displayFolder": "03 Payments"},
        {"name": "Net Paid Revenue", "expression": "[Order-Linked Successful Payment] - [Refunded Payment Amount]", "formatString": inr_fmt, "displayFolder": "03 Payments"},
        {"name": "Failed Payments", "expression": 'CALCULATE(COUNTROWS(FactPayments), FactPayments[payment_status] = "failed")', "formatString": int_fmt, "displayFolder": "03 Payments"},
        {"name": "Failed Payment Amount", "expression": 'COALESCE(CALCULATE(SUM(FactPayments[payment_amount]), FactPayments[payment_status] = "failed"), 0)', "formatString": inr_fmt, "displayFolder": "03 Payments"},
        {"name": "Successful Payment Rate", "expression": 'DIVIDE(CALCULATE(COUNTROWS(FactPayments), FactPayments[payment_status] = "successful"), COUNTROWS(FactPayments), 0)', "formatString": pct_fmt, "displayFolder": "03 Payments"},
        {"name": "Revenue by Month", "expression": "VAR CurrentMonth = MAX(DimDate[month_year])\nRETURN\nCALCULATE(\n\t[Net Paid Revenue],\n\tREMOVEFILTERS(DimDate),\n\tDimDate[month_year] = CurrentMonth\n)", "formatString": inr_fmt, "displayFolder": "04 Time Intelligence"},
        {"name": "Previous Month Net Revenue", "expression": "CALCULATE([Net Paid Revenue], DATEADD(DimDate[full_date], -1, MONTH))", "formatString": inr_fmt, "displayFolder": "04 Time Intelligence"},
        {"name": "MoM Net Revenue Change %", "expression": "VAR PrevRev = [Previous Month Net Revenue]\nRETURN\nDIVIDE([Net Paid Revenue] - PrevRev, PrevRev, BLANK())", "formatString": pct_fmt, "displayFolder": "04 Time Intelligence"},
        {"name": "Successful Payments (By Payment Date)", "expression": "CALCULATE([Successful Payment Amount], USERELATIONSHIP(FactPayments[payment_date_key], DimDate[date_key]))", "formatString": inr_fmt, "displayFolder": "04 Time Intelligence"},
        {"name": "Unique Customers", "expression": "CALCULATE(DISTINCTCOUNT(FactOrders[customer_id]), NOT ISBLANK(FactOrders[customer_id]))", "formatString": int_fmt, "displayFolder": "05 Customers"},
        {"name": "Repeat Customers", "expression": 'COUNTROWS(\n\tFILTER(\n\t\tVALUES(DimCustomer[customer_key]),\n\t\tDimCustomer[customer_key] <> "UNKNOWN"\n\t\t\t&& CALCULATE(DISTINCTCOUNT(FactOrders[order_id])) > 1\n\t)\n)', "formatString": int_fmt, "displayFolder": "05 Customers"},
        {"name": "New Customers", "expression": 'COUNTROWS(\n\tFILTER(\n\t\tVALUES(DimCustomer[customer_key]),\n\t\tDimCustomer[customer_key] <> "UNKNOWN"\n\t\t\t&& CALCULATE(DISTINCTCOUNT(FactOrders[order_id])) = 1\n\t)\n)', "formatString": int_fmt, "displayFolder": "05 Customers"},
        {"name": "Orders Per Customer", "expression": "DIVIDE(CALCULATE([Total Orders], DimCustomer[is_known_customer] = 1), [Unique Customers], 0)", "formatString": dec_fmt, "displayFolder": "05 Customers"},
        {"name": "Average Customer Purchase Value", "expression": "DIVIDE(CALCULATE([Gross Order Value], DimCustomer[is_known_customer] = 1), [Unique Customers], 0)", "formatString": inr_fmt, "displayFolder": "05 Customers"},
        {"name": "Pending Deliveries", "expression": 'CALCULATE(COUNTROWS(FactDeliveries), FactDeliveries[delivery_status] IN { "pending", "dispatched", "in_transit" })', "formatString": int_fmt, "displayFolder": "06 Fulfillment"},
        {"name": "Delivery Completion Rate", "expression": 'DIVIDE(CALCULATE(COUNTROWS(FactDeliveries), FactDeliveries[delivery_status] = "delivered"), COUNTROWS(FactDeliveries), 0)', "formatString": pct_fmt, "displayFolder": "06 Fulfillment"},
        {"name": "Deliveries Completed (By Delivery Date)", "expression": 'CALCULATE(COUNTROWS(FactDeliveries), FactDeliveries[delivery_status] = "delivered", USERELATIONSHIP(FactDeliveries[delivery_date_key], DimDate[date_key]))', "formatString": int_fmt, "displayFolder": "06 Fulfillment"},
        {"name": "Reconciliation Issue Count", "expression": "COUNTROWS(FactReconciliation)", "formatString": int_fmt, "displayFolder": "07 Reconciliation"},
        {"name": "Distinct Affected Orders", "expression": "CALCULATE(DISTINCTCOUNT(FactReconciliation[order_id]), NOT ISBLANK(FactReconciliation[order_id]))", "formatString": int_fmt, "displayFolder": "07 Reconciliation"},
        {"name": "Missing Payment Orders", "expression": 'CALCULATE(COUNTROWS(FactReconciliation), FactReconciliation[issue_type] = "ORDER_WITHOUT_PAYMENT")', "formatString": int_fmt, "displayFolder": "07 Reconciliation"},
        {"name": "Orphan Payments Count", "expression": 'CALCULATE(COUNTROWS(FactReconciliation), FactReconciliation[issue_type] = "PAYMENT_WITHOUT_ORDER")', "formatString": int_fmt, "displayFolder": "07 Reconciliation"},
        {"name": "Payment Mismatch Count", "expression": 'CALCULATE(COUNTROWS(FactReconciliation), FactReconciliation[issue_type] = "PAYMENT_AMOUNT_MISMATCH")', "formatString": int_fmt, "displayFolder": "07 Reconciliation"},
        {"name": "Cancelled Paid Orders", "expression": 'CALCULATE(COUNTROWS(FactReconciliation), FactReconciliation[issue_type] = "CANCELLED_WITH_SUCCESSFUL_PAYMENT")', "formatString": int_fmt, "displayFolder": "07 Reconciliation"},
        {"name": "Paid Without Delivery", "expression": 'CALCULATE(COUNTROWS(FactReconciliation), FactReconciliation[issue_type] = "PAID_WITHOUT_DELIVERY")', "formatString": int_fmt, "displayFolder": "07 Reconciliation"},
        {"name": "Cancelled Delivered Count", "expression": 'CALCULATE(COUNTROWS(FactReconciliation), FactReconciliation[issue_type] = "CANCELLED_ORDER_MARKED_DELIVERED")', "formatString": int_fmt, "displayFolder": "07 Reconciliation"},
        {"name": "Total Payment Difference (Abs INR)", "expression": "SUM(FactReconciliation[abs_difference_amount])", "formatString": inr_fmt, "displayFolder": "07 Reconciliation"},
    ]
    measures_m = 'let\n    Source = #table({"_Dummy"}, {{1}})\nin\n    Source'
    (tables_dir / "_Measures.tmdl").write_text(
        _format_tmdl_table(
            table_name="_Measures",
            columns=[{"name": "_Dummy", "dataType": "int64", "isHidden": True}],
            m_source=measures_m,
            measures=measures,
        ),
        encoding="utf-8",
    )


def _col_ref(entity: str, prop: str) -> dict:
    return {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}


def _meas_ref(prop: str) -> dict:
    return {"Measure": {"Expression": {"SourceRef": {"Entity": "_Measures"}}, "Property": prop}}


def _agg_ref(entity: str, prop: str, fn: int) -> dict:
    # fn: 0=Sum, 1=Avg, 2=DistinctCount, 3=Min, 4=Max, 5=CountNonNull
    return {"Aggregation": {"Expression": _col_ref(entity, prop), "Function": fn}}


def _top_n_filter(cat_ent: str, cat_col: str, meas_name: str, n: int = 10) -> str:
    flt = [
        {
            "name": f"Top{n}_{cat_ent}_{cat_col}",
            "expression": _col_ref(cat_ent, cat_col),
            "type": "TopN",
            "filter": {
                "Version": 2,
                "From": [
                    {"Name": "c", "Entity": cat_ent, "Type": 0},
                    {"Name": "m", "Entity": "_Measures", "Type": 0},
                ],
                "Where": [
                    {
                        "Condition": {
                            "Top": {
                                "Count": n,
                                "Direction": 2,
                                "Expression": {"Measure": {"Expression": {"SourceRef": {"Source": "m"}}, "Property": meas_name}},
                            }
                        }
                    }
                ],
                "OrderBy": [
                    {"Direction": 2, "Expression": {"Measure": {"Expression": {"SourceRef": {"Source": "m"}}, "Property": meas_name}}}
                ],
            },
            "howCreated": 0,
        }
    ]
    return json.dumps(flt, separators=(",", ":"))


def _vc(
    name: str,
    x: float,
    y: float,
    w: float,
    h: float,
    z: int,
    visual_type: str,
    title: str,
    projections: dict | None = None,
    from_entities: list[tuple[str, str]] | None = None,
    selects: list[dict] | None = None,
    where: list[dict] | None = None,
    order_by: list[dict] | None = None,
    extra_objects: dict | None = None,
    extra_single_visual: dict | None = None,
    sync_group: dict | None = None,
    filters_json: str = "[]",
) -> dict:
    objects: dict = {}
    if extra_objects:
        objects.update(extra_objects)

    vc_objects: dict = {
        "title": [
            {
                "properties": {
                    "show": {"expr": {"Literal": {"Value": "true"}}},
                    "text": {"expr": {"Literal": {"Value": f"'{title}'"}}},
                    "fontColor": {"solid": {"color": {"expr": {"Literal": {"Value": "'#0B1F3A'"}}}}},
                    "fontSize": {"expr": {"Literal": {"Value": "11D"}}},
                }
            }
        ],
        "background": [
            {
                "properties": {
                    "show": {"expr": {"Literal": {"Value": "true"}}},
                    "color": {"solid": {"color": {"expr": {"Literal": {"Value": "'#FFFFFF'"}}}}},
                    "transparency": {"expr": {"Literal": {"Value": "0D"}}},
                }
            }
        ],
        "border": [
            {
                "properties": {
                    "show": {"expr": {"Literal": {"Value": "true"}}},
                    "color": {"solid": {"color": {"expr": {"Literal": {"Value": "'#E2E8F0'"}}}}},
                    "radius": {"expr": {"Literal": {"Value": "6D"}}},
                }
            }
        ],
    }
    if visual_type == "card":
        vc_objects["title"][0]["properties"]["show"] = {"expr": {"Literal": {"Value": "false"}}}
    elif visual_type == "slicer":
        vc_objects["title"][0]["properties"]["show"] = {"expr": {"Literal": {"Value": "false"}}}
        vc_objects["padding"] = [
            {
                "properties": {
                    "top": {"expr": {"Literal": {"Value": "4D"}}},
                    "bottom": {"expr": {"Literal": {"Value": "4D"}}},
                    "left": {"expr": {"Literal": {"Value": "6D"}}},
                    "right": {"expr": {"Literal": {"Value": "6D"}}},
                }
            }
        ]
        objects.setdefault("header", [{"properties": {}}])
        objects["header"][0]["properties"].update(
            {
                "show": {"expr": {"Literal": {"Value": "true"}}},
                "text": {"expr": {"Literal": {"Value": f"'{title}'"}}},
                "fontColor": {"solid": {"color": {"expr": {"Literal": {"Value": "'#0B1F3A'"}}}}},
                "textSize": {"expr": {"Literal": {"Value": "9D"}}},
                "bold": {"expr": {"Literal": {"Value": "true"}}},
            }
        )
        objects.setdefault(
            "items",
            [
                {
                    "properties": {
                        "fontColor": {"solid": {"color": {"expr": {"Literal": {"Value": "'#0F172A'"}}}}},
                        "textSize": {"expr": {"Literal": {"Value": "9D"}}},
                    }
                }
            ],
        )

    sv: dict = {
        "visualType": visual_type,
        "drillFilterOtherVisuals": True,
        "objects": objects,
        "vcObjects": vc_objects,
    }
    if projections:
        sv["projections"] = projections
    if from_entities and selects:
        proto: dict = {
            "Version": 2,
            "From": [{"Name": alias, "Entity": ent, "Type": 0} for alias, ent in from_entities],
            "Select": selects,
        }
        if where:
            proto["Where"] = where
        if order_by:
            proto["OrderBy"] = order_by
        sv["prototypeQuery"] = proto
    if extra_single_visual:
        sv.update(extra_single_visual)
    if sync_group:
        sv["syncGroup"] = sync_group

    cfg = {
        "name": name,
        "layouts": [
            {
                "id": 0,
                "position": {"x": x, "y": y, "z": z, "width": w, "height": h, "tabOrder": z},
            }
        ],
        "singleVisual": sv,
    }
    return {
        "x": x,
        "y": y,
        "z": z,
        "width": w,
        "height": h,
        "config": json.dumps(cfg, separators=(",", ":")),
        "filters": filters_json,
    }


def _header_banner(page_id: str, title: str, subtitle: str) -> list[dict]:
    def _lit(val: str) -> dict:
        return {"expr": {"Literal": {"Value": val}}}

    def _solid(hex_color: str) -> dict:
        return {"solid": {"color": _lit(f"'{hex_color}'")}}

    banner_cfg = {
        "name": f"{page_id}_banner",
        "layouts": [{"id": 0, "position": {"x": 0, "y": 0, "z": 0, "width": 1280, "height": 48, "tabOrder": 0}}],
        "singleVisual": {
            "visualType": "textbox",
            "drillFilterOtherVisuals": False,
            "objects": {
                "general": [
                    {
                        "properties": {
                            "paragraphs": [
                                {
                                    "textRuns": [
                                        {
                                            "value": title,
                                            "textStyle": {"fontWeight": "bold", "fontSize": "14pt", "color": "#FFFFFF"},
                                        }
                                    ]
                                },
                                {
                                    "textRuns": [
                                        {
                                            "value": subtitle,
                                            "textStyle": {"fontSize": "8.5pt", "color": "#94A3B8"},
                                        }
                                    ]
                                },
                            ]
                        }
                    }
                ],
            },
            "vcObjects": {
                "background": [{"properties": {"show": _lit("true"), "color": _solid("#0B1F3A")}}],
                "border": [{"properties": {"show": _lit("false")}}],
                "padding": [{"properties": {"top": _lit("4D"), "bottom": _lit("2D"), "left": _lit("12D"), "right": _lit("8D")}}],
            },
        },
    }
    clear_cfg = {
        "name": f"{page_id}_clear_btn",
        "layouts": [{"id": 0, "position": {"x": 1142, "y": 8, "z": 10, "width": 122, "height": 32, "tabOrder": 10}}],
        "singleVisual": {
            "visualType": "actionButton",
            "drillFilterOtherVisuals": False,
            "objects": {
                "icon": [
                    {"properties": {"show": _lit("false")}},
                    {"properties": {"shapeType": _lit("'blank'")}, "selector": {"id": "default"}},
                ],
                "text": [
                    {"properties": {"show": _lit("true")}},
                    {
                        "properties": {
                            "text": _lit("'Clear Filters'"),
                            "fontColor": _solid("#FFFFFF"),
                            "fontSize": _lit("9.5D"),
                            "bold": _lit("true"),
                            "horizontalAlignment": _lit("'center'"),
                            "verticalAlignment": _lit("'middle'"),
                            "leftMargin": _lit("4D"),
                            "rightMargin": _lit("4D"),
                            "topMargin": _lit("2D"),
                            "bottomMargin": _lit("2D"),
                        },
                        "selector": {"id": "default"},
                    },
                    {
                        "properties": {
                            "text": _lit("'Clear Filters'"),
                            "fontColor": _solid("#FFFFFF"),
                            "fontSize": _lit("9.5D"),
                            "bold": _lit("true"),
                        },
                        "selector": {"id": "hover"},
                    },
                ],
                "fill": [
                    {"properties": {"show": _lit("true")}},
                    {"properties": {"fillColor": _solid("#0D9488"), "transparency": _lit("0D")}, "selector": {"id": "default"}},
                    {"properties": {"fillColor": _solid("#14B8A6"), "transparency": _lit("0D")}, "selector": {"id": "hover"}},
                ],
                "outline": [
                    {"properties": {"show": _lit("true")}},
                    {"properties": {"lineColor": _solid("#2DD4BF"), "weight": _lit("1D"), "transparency": _lit("0D")}, "selector": {"id": "default"}},
                    {"properties": {"lineColor": _solid("#FFFFFF"), "weight": _lit("1D"), "transparency": _lit("0D")}, "selector": {"id": "hover"}},
                ],
            },
            "vcObjects": {
                "background": [{"properties": {"show": _lit("false")}}],
                "border": [{"properties": {"show": _lit("false")}}],
                "visualLink": [
                    {
                        "properties": {
                            "show": _lit("true"),
                            "type": _lit("'ClearAllSlicers'"),
                        }
                    }
                ],
            },
        },
    }
    nav_pages = [
        ("1. Overview", "ReportSectionPage1", 600, 102),
        ("2. Sales", "ReportSectionPage2", 708, 92),
        ("3. Customers", "ReportSectionPage3", 806, 108),
        ("4. Payments", "ReportSectionPage4", 920, 104),
        ("5. Recon", "ReportSectionPage5", 1030, 96),
    ]
    nav_buttons = []
    for idx, (lbl, target_sec, bx, bw) in enumerate(nav_pages, start=2):
        is_current = (
            (page_id == "p1" and target_sec == "ReportSectionPage1")
            or (page_id == "p2" and target_sec == "ReportSectionPage2")
            or (page_id == "p3" and target_sec == "ReportSectionPage3")
            or (page_id == "p4" and target_sec == "ReportSectionPage4")
            or (page_id == "p5" and target_sec == "ReportSectionPage5")
        )
        bg = "#1E3A5F" if is_current else "#132B4C"
        border_hex = "#0D9488" if is_current else "#475569"
        nav_cfg = {
            "name": f"{page_id}_nav_{idx}",
            "layouts": [{"id": 0, "position": {"x": bx, "y": 8, "z": idx, "width": bw, "height": 32, "tabOrder": idx}}],
            "singleVisual": {
                "visualType": "actionButton",
                "drillFilterOtherVisuals": False,
                "objects": {
                    "icon": [
                        {"properties": {"show": _lit("false")}},
                        {"properties": {"shapeType": _lit("'blank'")}, "selector": {"id": "default"}},
                    ],
                    "text": [
                        {"properties": {"show": _lit("true")}},
                        {
                            "properties": {
                                "text": _lit(f"'{lbl}'"),
                                "fontColor": _solid("#FFFFFF"),
                                "fontSize": _lit("9.5D"),
                                "bold": _lit("true" if is_current else "false"),
                                "horizontalAlignment": _lit("'center'"),
                                "verticalAlignment": _lit("'middle'"),
                                "leftMargin": _lit("4D"),
                                "rightMargin": _lit("4D"),
                                "topMargin": _lit("2D"),
                                "bottomMargin": _lit("2D"),
                            },
                            "selector": {"id": "default"},
                        },
                        {
                            "properties": {
                                "text": _lit(f"'{lbl}'"),
                                "fontColor": _solid("#FFFFFF"),
                                "fontSize": _lit("9.5D"),
                                "bold": _lit("true"),
                            },
                            "selector": {"id": "hover"},
                        },
                    ],
                    "fill": [
                        {"properties": {"show": _lit("true")}},
                        {"properties": {"fillColor": _solid(bg), "transparency": _lit("0D")}, "selector": {"id": "default"}},
                        {"properties": {"fillColor": _solid("#1D4ED8"), "transparency": _lit("0D")}, "selector": {"id": "hover"}},
                    ],
                    "outline": [
                        {"properties": {"show": _lit("true")}},
                        {"properties": {"lineColor": _solid(border_hex), "weight": _lit("2D" if is_current else "1D"), "transparency": _lit("0D")}, "selector": {"id": "default"}},
                        {"properties": {"lineColor": _solid("#14B8A6"), "weight": _lit("2D"), "transparency": _lit("0D")}, "selector": {"id": "hover"}},
                    ],
                },
                "vcObjects": {
                    "background": [{"properties": {"show": _lit("false")}}],
                    "border": [{"properties": {"show": _lit("false")}}],
                    "visualLink": [
                        {
                            "properties": {
                                "show": _lit("true"),
                                "type": _lit("'PageNavigation'"),
                                "navigationSection": _lit(f"'{target_sec}'"),
                            }
                        }
                    ],
                },
            },
        }
        nav_buttons.append({"x": bx, "y": 8, "z": idx, "width": bw, "height": 32, "config": json.dumps(nav_cfg, separators=(",", ":")), "filters": "[]"})

    return [
        {"x": 0, "y": 0, "z": 0, "width": 1280, "height": 48, "config": json.dumps(banner_cfg, separators=(",", ":")), "filters": "[]"},
        *nav_buttons,
        {"x": 1142, "y": 8, "z": 10, "width": 122, "height": 32, "config": json.dumps(clear_cfg, separators=(",", ":")), "filters": "[]"},
    ]


def _global_slicers(page_id: str) -> list[dict]:
    slicer_defs = [
        ("Order Date", "DimDate", "full_date", 16, 250, "between", "SyncOrderDate"),
        ("Source System", "DimSource", "source_label", 274, 210, "dropdown", "SyncSource"),
        ("City", "DimCustomer", "city", 492, 240, "dropdown", "SyncCity"),
        ("Product Category", "DimProduct", "category", 740, 260, "dropdown", "SyncCategory"),
        ("Order Status", "DimOrderStatus", "status_label", 1008, 256, "dropdown", "SyncOrderStatus"),
    ]
    out = []
    for idx, (label, ent, col, x, w, mode, sync_id) in enumerate(slicer_defs, start=20):
        extra_obj: dict = {
            "data": [{"properties": {"mode": {"expr": {"Literal": {"Value": "'Between'" if mode == "between" else "'Dropdown'"}}}}}]
        }
        if mode == "between":
            extra_obj["slider"] = [{"properties": {"show": {"expr": {"Literal": {"Value": "false"}}}}}]
            extra_obj["date"] = [
                {
                    "properties": {
                        "fontColor": {"solid": {"color": {"expr": {"Literal": {"Value": "'#0F172A'"}}}}},
                        "background": {"solid": {"color": {"expr": {"Literal": {"Value": "'#F8FAFC'"}}}}},
                        "textSize": {"expr": {"Literal": {"Value": "9D"}}},
                    }
                }
            ]
        out.append(
            _vc(
                name=f"{page_id}_slicer_{col}",
                x=x,
                y=54,
                w=w,
                h=68,
                z=idx,
                visual_type="slicer",
                title=label,
                projections={"Values": [{"queryRef": f"{ent}.{col}", "active": True}]},
                from_entities=[("d", ent)],
                selects=[{"Column": {"Expression": {"SourceRef": {"Source": "d"}}, "Property": col}, "Name": f"{ent}.{col}"}],
                extra_objects=extra_obj,
                sync_group={"groupName": sync_id, "fieldChanges": True, "filterChanges": True},
            )
        )
    return out


def _card(name: str, x: float, y: float, w: float, h: float, z: int, title: str, measure_name: str, accent_hex: str = "#0B1F3A") -> dict:
    return _vc(
        name=name,
        x=x,
        y=y,
        w=w,
        h=h,
        z=z,
        visual_type="card",
        title=title,
        projections={"Values": [{"queryRef": f"_Measures.{measure_name}"}]},
        from_entities=[("m", "_Measures")],
        selects=[{"Measure": {"Expression": {"SourceRef": {"Source": "m"}}, "Property": measure_name}, "Name": f"_Measures.{measure_name}"}],
        extra_objects={
            "labels": [{"properties": {"color": {"solid": {"color": {"expr": {"Literal": {"Value": f"'{accent_hex}'"}}}}}}}]
        },
    )


def _table_visual(
    name: str,
    x: float,
    y: float,
    w: float,
    h: float,
    z: int,
    title: str,
    cols: list[tuple[str, str, bool]],
    extra_objects: dict | None = None,
) -> dict:
    # cols: list of (Entity, Property, is_measure)
    aliases = {}
    from_entities = []
    selects = []
    proj_vals = []
    for ent, prop, is_m in cols:
        if ent not in aliases:
            al = f"t{len(aliases)}"
            aliases[ent] = al
            from_entities.append((al, ent))
        al = aliases[ent]
        qref = f"{ent}.{prop}"
        proj_vals.append({"queryRef": qref})
        if is_m:
            selects.append({"Measure": {"Expression": {"SourceRef": {"Source": al}}, "Property": prop}, "Name": qref})
        else:
            selects.append({"Column": {"Expression": {"SourceRef": {"Source": al}}, "Property": prop}, "Name": qref})

    return _vc(
        name=name,
        x=x,
        y=y,
        w=w,
        h=h,
        z=z,
        visual_type="tableEx",
        title=title,
        projections={"Values": proj_vals},
        from_entities=from_entities,
        selects=selects,
        extra_objects=extra_objects,
    )


def _chart_xy(
    name: str,
    x: float,
    y: float,
    w: float,
    h: float,
    z: int,
    visual_type: str,
    title: str,
    cat_ent: str,
    cat_col: str,
    y_measures: list[str],
    series_ent_col: tuple[str, str] | None = None,
    top_n: int | None = None,
    where: list[dict] | None = None,
) -> dict:
    aliases = {cat_ent: "c", "_Measures": "m"}
    from_entities = [("c", cat_ent), ("m", "_Measures")]
    if series_ent_col and series_ent_col[0] not in aliases:
        aliases[series_ent_col[0]] = "s"
        from_entities.append(("s", series_ent_col[0]))

    projections: dict = {
        "Category": [{"queryRef": f"{cat_ent}.{cat_col}", "active": True}],
        "Y": [{"queryRef": f"_Measures.{m}"} for m in y_measures],
    }
    selects = [
        {"Column": {"Expression": {"SourceRef": {"Source": "c"}}, "Property": cat_col}, "Name": f"{cat_ent}.{cat_col}"}
    ] + [
        {"Measure": {"Expression": {"SourceRef": {"Source": "m"}}, "Property": m}, "Name": f"_Measures.{m}"}
        for m in y_measures
    ]
    if series_ent_col:
        se, sc = series_ent_col
        sal = aliases[se]
        projections["Series"] = [{"queryRef": f"{se}.{sc}"}]
        selects.append({"Column": {"Expression": {"SourceRef": {"Source": sal}}, "Property": sc}, "Name": f"{se}.{sc}"})

    order_by = [{"Direction": 2, "Expression": {"Measure": {"Expression": {"SourceRef": {"Source": "m"}}, "Property": y_measures[0]}}}]
    if visual_type == "lineChart":
        order_by = [{"Direction": 1, "Expression": {"Column": {"Expression": {"SourceRef": {"Source": "c"}}, "Property": cat_col}}}]

    filters_json = _top_n_filter(cat_ent, cat_col, y_measures[0], top_n) if top_n else "[]"
    return _vc(
        name=name,
        x=x,
        y=y,
        w=w,
        h=h,
        z=z,
        visual_type=visual_type,
        title=title,
        projections=projections,
        from_entities=from_entities,
        selects=selects,
        where=where,
        order_by=order_by,
        filters_json=filters_json,
    )


def build_report() -> None:
    res_dir = REP_DIR / "StaticResources" / "RegisteredResources"
    res_dir.mkdir(parents=True, exist_ok=True)
    theme_src = POWERBI_DIR / "themes" / "ShopSphere_Enterprise_Theme.json"
    theme_dest = res_dir / "ShopSphere_Enterprise_Theme.json"
    shutil.copyfile(theme_src, theme_dest)

    (REP_DIR / ".platform").write_text(
        json.dumps(
            {
                "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.1.0/schema.json",
                "metadata": {"type": "Report", "displayName": PROJECT_NAME},
                "config": {"version": "2.0", "logicalId": _uid("platform.report")},
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    (REP_DIR / "definition.pbir").write_text(
        json.dumps(
            {
                "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/1.0.0/schema.json",
                "version": "4.0",
                "datasetReference": {
                    "byPath": {"path": f"../{PROJECT_NAME}.SemanticModel"},
                    "byConnection": None,
                },
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    # Page 1: Executive Overview
    p1_visuals = (
        _header_banner("p1", "ShopSphere | E-Commerce Business Overview", "Unified Website & Mobile Platform Performance | INR")
        + _global_slicers("p1")
        + [
            _card("p1_kpi_orders", 16, 128, 200, 78, 30, "Total Orders", "Total Orders"),
            _card("p1_kpi_gross", 224, 128, 208, 78, 31, "Gross Order Value", "Gross Order Value", "#0D9488"),
            _card("p1_kpi_paid", 440, 128, 212, 78, 32, "Successful Payment Amount", "Successful Payment Amount", "#16A34A"),
            _card("p1_kpi_aov", 660, 128, 198, 78, 33, "Average Order Value", "Average Order Value"),
            _card("p1_kpi_cust", 866, 128, 188, 78, 34, "Unique Customers", "Unique Customers"),
            _card("p1_kpi_recon", 1062, 128, 202, 78, 35, "Reconciliation Issues", "Reconciliation Issue Count", "#DC2626"),
            _chart_xy("p1_monthly_rev", 16, 214, 560, 240, 36, "lineChart", "Monthly Revenue Trend (Gross vs Net Paid INR)", "DimDate", "month_year", ["Gross Order Value", "Net Paid Revenue"]),
            _chart_xy("p1_web_mob", 584, 214, 340, 240, 37, "clusteredColumnChart", "Website vs Mobile Performance", "DimSource", "source_label", ["Total Orders", "Gross Order Value"]),
            _chart_xy("p1_status_donut", 932, 214, 332, 240, 38, "donutChart", "Order Status Distribution", "DimOrderStatus", "status_label", ["Total Orders"]),
            _chart_xy("p1_cat_bar", 16, 462, 396, 244, 39, "clusteredBarChart", "Revenue by Product Category", "DimProduct", "category", ["Gross Order Value"]),
            _chart_xy("p1_city_bar", 420, 462, 380, 244, 40, "clusteredBarChart", "Sales by City", "DimCustomer", "city", ["Gross Order Value"]),
            _table_visual(
                "p1_recent_alerts",
                808,
                462,
                456,
                244,
                41,
                "Recent Business Alerts (Reconciliation)",
                [
                    ("FactReconciliation", "order_id", False),
                    ("FactReconciliation", "source_system", False),
                    ("FactReconciliation", "issue_type", False),
                    ("FactReconciliation", "severity", False),
                    ("FactReconciliation", "difference_amount", False),
                ],
            ),
        ]
    )

    # Page 2: Sales and Product Analytics
    p2_visuals = (
        _header_banner("p2", "Sales Performance & Product Intelligence", "Category Mix, Top 10 Products & Low-Stock Risk (<= 5)")
        + _global_slicers("p2")
        + [
            _chart_xy("p2_monthly_rev", 16, 130, 412, 248, 30, "lineChart", "Monthly Revenue Trend (Gross vs Active INR)", "DimDate", "month_year", ["Gross Order Value", "Active Order Value"]),
            _chart_xy("p2_cat_bar", 436, 130, 404, 248, 31, "clusteredBarChart", "Sales by Category (Gross INR)", "DimProduct", "category", ["Gross Order Value"]),
            _chart_xy("p2_top10_prod", 848, 130, 416, 248, 32, "clusteredBarChart", "Top 10 Products by Sales Value", "DimProduct", "product_name", ["Gross Order Value"], top_n=10),
            _vc(
                name="p2_scatter",
                x=16,
                y=386,
                w=412,
                h=320,
                z=33,
                visual_type="scatterChart",
                title="Units Sold vs Sales Revenue by Product",
                projections={
                    "Category": [{"queryRef": "DimProduct.product_name"}],
                    "Series": [{"queryRef": "DimProduct.category"}],
                    "X": [{"queryRef": "_Measures.Total Units Sold"}],
                    "Y": [{"queryRef": "_Measures.Gross Order Value"}],
                },
                from_entities=[("p", "DimProduct"), ("m", "_Measures")],
                selects=[
                    {"Column": {"Expression": {"SourceRef": {"Source": "p"}}, "Property": "product_name"}, "Name": "DimProduct.product_name"},
                    {"Column": {"Expression": {"SourceRef": {"Source": "p"}}, "Property": "category"}, "Name": "DimProduct.category"},
                    {"Measure": {"Expression": {"SourceRef": {"Source": "m"}}, "Property": "Total Units Sold"}, "Name": "_Measures.Total Units Sold"},
                    {"Measure": {"Expression": {"SourceRef": {"Source": "m"}}, "Property": "Gross Order Value"}, "Name": "_Measures.Gross Order Value"},
                ],
            ),
            _chart_xy("p2_source_contrib", 436, 386, 320, 320, 34, "stackedColumnChart", "Source System Contribution by Month", "DimDate", "month_year", ["Gross Order Value"], series_ent_col=("DimSource", "source_label")),
            _table_visual(
                "p2_prod_stock_table",
                764,
                386,
                500,
                320,
                35,
                "Product Sales & Low-Stock Risk Monitor (Threshold <= 5)",
                [
                    ("DimProduct", "product_id", False),
                    ("DimProduct", "product_name", False),
                    ("DimProduct", "category", False),
                    ("_Measures", "Total Units Sold", True),
                    ("_Measures", "Gross Order Value", True),
                    ("DimProduct", "stock_quantity", False),
                    ("DimProduct", "stock_risk", False),
                ],
                extra_objects={
                    "values": [
                        {
                            "properties": {
                                "backColor": {
                                    "solid": {
                                        "color": {
                                            "expr": {
                                                "Conditional": {
                                                    "Cases": [
                                                        {
                                                            "Condition": {
                                                                "Comparison": {
                                                                    "ComparisonKind": 0,
                                                                    "Left": _col_ref("DimProduct", "is_low_stock"),
                                                                    "Right": {"Literal": {"Value": "1L"}},
                                                                }
                                                            },
                                                            "Value": {"Literal": {"Value": "'#FEE2E2'"}},
                                                        }
                                                    ],
                                                    "Else": {"Literal": {"Value": "'#FFFFFF'"}},
                                                }
                                            }
                                        }
                                    }
                                }
                            },
                            "selector": {"metadata": "DimProduct.stock_risk"},
                        }
                    ]
                },
            ),
        ]
    )

    # Page 3: Customer and Geographical Analytics
    p3_visuals = (
        _header_banner("p3", "Customer Intelligence & Regional Performance", "Repeat Purchase Behavior, City Contribution & Customer Value")
        + _global_slicers("p3")
        + [
            _card("p3_kpi_unique", 16, 128, 240, 78, 30, "Unique Customers", "Unique Customers"),
            _card("p3_kpi_repeat", 264, 128, 240, 78, 31, "Repeat Customers (>1 Order)", "Repeat Customers", "#16A34A"),
            _card("p3_kpi_freq", 512, 128, 240, 78, 32, "Orders Per Customer", "Orders Per Customer"),
            _card("p3_kpi_avgval", 760, 128, 250, 78, 33, "Avg Customer Purchase Value", "Average Customer Purchase Value", "#0D9488"),
            _card("p3_kpi_new", 1018, 128, 246, 78, 34, "One-Time Customers", "New Customers"),
            _chart_xy("p3_top10_cust", 16, 214, 490, 242, 35, "clusteredBarChart", "Top 10 Customers by Purchase Value", "DimCustomer", "customer_name", ["Gross Order Value"], top_n=10),
            _chart_xy("p3_city_sales", 514, 214, 440, 242, 36, "clusteredBarChart", "Sales by City (Gross INR)", "DimCustomer", "city", ["Gross Order Value"]),
            _chart_xy("p3_new_vs_rep", 962, 214, 302, 242, 37, "donutChart", "New vs Repeat Customers", "DimCustomer", "customer_segment", ["Unique Customers"]),
            _chart_xy("p3_cust_freq", 16, 464, 430, 242, 38, "clusteredColumnChart", "Customer Purchase Frequency Distribution", "DimCustomer", "lifetime_orders", ["Unique Customers"]),
            _table_visual(
                "p3_cust_detail",
                454,
                464,
                810,
                242,
                39,
                "Customer Purchase & Regional Detail",
                [
                    ("DimCustomer", "customer_id", False),
                    ("DimCustomer", "customer_name", False),
                    ("DimCustomer", "city", False),
                    ("DimCustomer", "customer_segment", False),
                    ("_Measures", "Total Orders", True),
                    ("_Measures", "Total Units Sold", True),
                    ("_Measures", "Gross Order Value", True),
                ],
            ),
        ]
    )

    # Page 4: Payment and Delivery Analytics
    p4_extra_slicers = [
        _vc(
            name="p4_slicer_pay_status",
            x=16,
            y=128,
            w=155,
            h=78,
            z=30,
            visual_type="slicer",
            title="Payment Status",
            projections={"Values": [{"queryRef": "FactPayments.payment_status", "active": True}]},
            from_entities=[("p", "FactPayments")],
            selects=[{"Column": {"Expression": {"SourceRef": {"Source": "p"}}, "Property": "payment_status"}, "Name": "FactPayments.payment_status"}],
            extra_objects={"data": [{"properties": {"mode": {"expr": {"Literal": {"Value": "'Dropdown'"}}}}}]},
        ),
        _vc(
            name="p4_slicer_delv_status",
            x=179,
            y=128,
            w=155,
            h=78,
            z=31,
            visual_type="slicer",
            title="Delivery Status",
            projections={"Values": [{"queryRef": "FactDeliveries.delivery_status", "active": True}]},
            from_entities=[("d", "FactDeliveries")],
            selects=[{"Column": {"Expression": {"SourceRef": {"Source": "d"}}, "Property": "delivery_status"}, "Name": "FactDeliveries.delivery_status"}],
            extra_objects={"data": [{"properties": {"mode": {"expr": {"Literal": {"Value": "'Dropdown'"}}}}}]},
        ),
        _vc(
            name="p4_slicer_pay_method",
            x=342,
            y=128,
            w=155,
            h=78,
            z=32,
            visual_type="slicer",
            title="Payment Method",
            projections={"Values": [{"queryRef": "FactPayments.payment_method", "active": True}]},
            from_entities=[("p", "FactPayments")],
            selects=[{"Column": {"Expression": {"SourceRef": {"Source": "p"}}, "Property": "payment_method"}, "Name": "FactPayments.payment_method"}],
            extra_objects={"data": [{"properties": {"mode": {"expr": {"Literal": {"Value": "'Dropdown'"}}}}}]},
        ),
    ]
    p4_visuals = (
        _header_banner("p4", "Payment & Fulfillment Monitoring", "Payments, Deliveries & Right-Click Order Drill-Through")
        + _global_slicers("p4")
        + p4_extra_slicers
        + [
            _card("p4_kpi_succ_amt", 505, 128, 195, 78, 33, "Successful Payment Amount", "Successful Payment Amount", "#16A34A"),
            _card("p4_kpi_fail_amt", 708, 128, 180, 78, 34, "Failed Payment Amount", "Failed Payment Amount", "#DC2626"),
            _card("p4_kpi_pend_delv", 896, 128, 180, 78, 35, "Pending Deliveries", "Pending Deliveries", "#D97706"),
            _card("p4_kpi_paid_nodelv", 1084, 128, 180, 78, 36, "Paid Without Delivery", "Paid Without Delivery", "#DC2626"),
            _vc(
                name="p4_pay_donut",
                x=16,
                y=214,
                w=330,
                h=242,
                z=37,
                visual_type="donutChart",
                title="Payment Status Distribution",
                projections={"Category": [{"queryRef": "FactPayments.payment_status"}], "Y": [{"queryRef": "CountNonNull(FactPayments.payment_id)"}]},
                from_entities=[("p", "FactPayments")],
                selects=[
                    {"Column": {"Expression": {"SourceRef": {"Source": "p"}}, "Property": "payment_status"}, "Name": "FactPayments.payment_status"},
                    {"Aggregation": {"Expression": {"Column": {"Expression": {"SourceRef": {"Source": "p"}}, "Property": "payment_id"}}, "Function": 5}, "Name": "CountNonNull(FactPayments.payment_id)"},
                ],
            ),
            _vc(
                name="p4_pay_method_stack",
                x=354,
                y=214,
                w=470,
                h=242,
                z=38,
                visual_type="stackedColumnChart",
                title="Payment Method Performance by Status (INR)",
                projections={
                    "Category": [{"queryRef": "FactPayments.payment_method"}],
                    "Series": [{"queryRef": "FactPayments.payment_status"}],
                    "Y": [{"queryRef": "Sum(FactPayments.payment_amount)"}],
                },
                from_entities=[("p", "FactPayments")],
                selects=[
                    {"Column": {"Expression": {"SourceRef": {"Source": "p"}}, "Property": "payment_method"}, "Name": "FactPayments.payment_method"},
                    {"Column": {"Expression": {"SourceRef": {"Source": "p"}}, "Property": "payment_status"}, "Name": "FactPayments.payment_status"},
                    {"Aggregation": {"Expression": {"Column": {"Expression": {"SourceRef": {"Source": "p"}}, "Property": "payment_amount"}}, "Function": 0}, "Name": "Sum(FactPayments.payment_amount)"},
                ],
            ),
            _vc(
                name="p4_delv_bar",
                x=832,
                y=214,
                w=432,
                h=242,
                z=39,
                visual_type="clusteredBarChart",
                title="Delivery Status Distribution",
                projections={"Category": [{"queryRef": "FactDeliveries.delivery_status"}], "Y": [{"queryRef": "CountNonNull(FactDeliveries.delivery_id)"}]},
                from_entities=[("d", "FactDeliveries")],
                selects=[
                    {"Column": {"Expression": {"SourceRef": {"Source": "d"}}, "Property": "delivery_status"}, "Name": "FactDeliveries.delivery_status"},
                    {"Aggregation": {"Expression": {"Column": {"Expression": {"SourceRef": {"Source": "d"}}, "Property": "delivery_id"}}, "Function": 5}, "Name": "CountNonNull(FactDeliveries.delivery_id)"},
                ],
            ),
            _chart_xy(
                "p4_delv_vs_ret",
                16,
                464,
                450,
                242,
                40,
                "clusteredColumnChart",
                "Delivered vs Returned Orders",
                "DimOrderStatus",
                "status_label",
                ["Total Orders"],
                where=[
                    {
                        "Condition": {
                            "In": {
                                "Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "c"}}, "Property": "order_status"}}],
                                "Values": [[{"Literal": {"Value": "'delivered'"}}], [{"Literal": {"Value": "'returned'"}}]],
                            }
                        }
                    }
                ],
            ),
            _vc(
                name="p4_matrix",
                x=474,
                y=464,
                w=790,
                h=242,
                z=41,
                visual_type="pivotTable",
                title="Order Status vs Payment Status Matrix (Transactions)",
                projections={
                    "Rows": [{"queryRef": "DimOrderStatus.status_label"}],
                    "Columns": [{"queryRef": "FactPayments.payment_status"}],
                    "Values": [{"queryRef": "CountNonNull(FactPayments.payment_id)"}],
                },
                from_entities=[("s", "DimOrderStatus"), ("p", "FactPayments")],
                selects=[
                    {"Column": {"Expression": {"SourceRef": {"Source": "s"}}, "Property": "status_label"}, "Name": "DimOrderStatus.status_label"},
                    {"Column": {"Expression": {"SourceRef": {"Source": "p"}}, "Property": "payment_status"}, "Name": "FactPayments.payment_status"},
                    {"Aggregation": {"Expression": {"Column": {"Expression": {"SourceRef": {"Source": "p"}}, "Property": "payment_id"}}, "Function": 5}, "Name": "CountNonNull(FactPayments.payment_id)"},
                ],
            ),
        ]
    )

    # Page 5: Reconciliation and Data Quality
    p5_visuals = (
        _header_banner("p5", "Order Reconciliation & Data Quality Control", "All 6 Mandatory Exception Scenarios | Issue Instances vs Distinct Orders")
        + _global_slicers("p5")
        + [
            _card("p5_kpi_total_issues", 16, 128, 200, 78, 30, "Total Reconciliation Issues", "Reconciliation Issue Count", "#DC2626"),
            _card("p5_kpi_dist_orders", 224, 128, 200, 78, 31, "Distinct Affected Orders", "Distinct Affected Orders", "#0B1F3A"),
            _card("p5_kpi_miss_pay", 432, 128, 200, 78, 32, "Missing Payment Orders", "Missing Payment Orders", "#D97706"),
            _card("p5_kpi_mismatch", 640, 128, 200, 78, 33, "Payment Mismatches", "Payment Mismatch Count", "#D97706"),
            _card("p5_kpi_canc_paid", 848, 128, 208, 78, 34, "Cancelled Paid Orders", "Cancelled Paid Orders", "#DC2626"),
            _card("p5_kpi_paid_nodelv", 1064, 128, 200, 78, 35, "Paid Without Delivery", "Paid Without Delivery", "#DC2626"),
            _vc(
                name="p5_issues_by_type",
                x=16,
                y=214,
                w=360,
                h=226,
                z=36,
                visual_type="clusteredBarChart",
                title="Reconciliation Issues by Type",
                projections={"Category": [{"queryRef": "FactReconciliation.issue_type"}], "Y": [{"queryRef": "_Measures.Reconciliation Issue Count"}]},
                from_entities=[("r", "FactReconciliation"), ("m", "_Measures")],
                selects=[
                    {"Column": {"Expression": {"SourceRef": {"Source": "r"}}, "Property": "issue_type"}, "Name": "FactReconciliation.issue_type"},
                    {"Measure": {"Expression": {"SourceRef": {"Source": "m"}}, "Property": "Reconciliation Issue Count"}, "Name": "_Measures.Reconciliation Issue Count"},
                ],
            ),
            _chart_xy("p5_issues_month", 384, 214, 280, 226, 37, "clusteredColumnChart", "Reconciliation Issues by Month", "DimDate", "month_year", ["Reconciliation Issue Count"]),
            _vc(
                name="p5_amt_compare",
                x=672,
                y=214,
                w=320,
                h=226,
                z=38,
                visual_type="clusteredBarChart",
                title="Expected vs Paid Amount by Issue Type",
                projections={
                    "Category": [{"queryRef": "FactReconciliation.issue_type"}],
                    "Y": [{"queryRef": "Sum(FactReconciliation.expected_amount)"}, {"queryRef": "Sum(FactReconciliation.actual_payment_amount)"}],
                },
                from_entities=[("r", "FactReconciliation")],
                selects=[
                    {"Column": {"Expression": {"SourceRef": {"Source": "r"}}, "Property": "issue_type"}, "Name": "FactReconciliation.issue_type"},
                    {"Aggregation": {"Expression": {"Column": {"Expression": {"SourceRef": {"Source": "r"}}, "Property": "expected_amount"}}, "Function": 0}, "Name": "Sum(FactReconciliation.expected_amount)"},
                    {"Aggregation": {"Expression": {"Column": {"Expression": {"SourceRef": {"Source": "r"}}, "Property": "actual_payment_amount"}}, "Function": 0}, "Name": "Sum(FactReconciliation.actual_payment_amount)"},
                ],
            ),
            _vc(
                name="p5_diff_dist",
                x=1000,
                y=214,
                w=264,
                h=226,
                z=39,
                visual_type="clusteredBarChart",
                title="Difference Amount Distribution (Abs INR)",
                projections={"Category": [{"queryRef": "FactReconciliation.order_id"}], "Y": [{"queryRef": "Sum(FactReconciliation.abs_difference_amount)"}]},
                from_entities=[("r", "FactReconciliation")],
                selects=[
                    {"Column": {"Expression": {"SourceRef": {"Source": "r"}}, "Property": "order_id"}, "Name": "FactReconciliation.order_id"},
                    {"Aggregation": {"Expression": {"Column": {"Expression": {"SourceRef": {"Source": "r"}}, "Property": "abs_difference_amount"}}, "Function": 0}, "Name": "Sum(FactReconciliation.abs_difference_amount)"},
                ],
            ),
            _table_visual(
                "p5_recon_detail",
                16,
                448,
                1248,
                258,
                40,
                "Interactive Reconciliation Control Table (Use Visual '...' -> Export Data for Filtered CSV)",
                [
                    ("FactReconciliation", "order_id", False),
                    ("FactReconciliation", "source_system", False),
                    ("DimCustomer", "customer_name", False),
                    ("FactReconciliation", "order_date", False),
                    ("FactReconciliation", "order_status", False),
                    ("FactReconciliation", "payment_status", False),
                    ("FactReconciliation", "delivery_status", False),
                    ("FactReconciliation", "expected_amount", False),
                    ("FactReconciliation", "actual_payment_amount", False),
                    ("FactReconciliation", "difference_amount", False),
                    ("FactReconciliation", "issue_type", False),
                    ("FactReconciliation", "severity", False),
                ],
                extra_objects={
                    "values": [
                        {
                            "properties": {
                                "backColor": {
                                    "solid": {
                                        "color": {
                                            "expr": {
                                                "Conditional": {
                                                    "Cases": [
                                                        {
                                                            "Condition": {
                                                                "Comparison": {
                                                                    "ComparisonKind": 0,
                                                                    "Left": _col_ref("FactReconciliation", "severity"),
                                                                    "Right": {"Literal": {"Value": "'CRITICAL'"}},
                                                                }
                                                            },
                                                            "Value": {"Literal": {"Value": "'#FEE2E2'"}},
                                                        },
                                                        {
                                                            "Condition": {
                                                                "Comparison": {
                                                                    "ComparisonKind": 0,
                                                                    "Left": _col_ref("FactReconciliation", "severity"),
                                                                    "Right": {"Literal": {"Value": "'HIGH'"}},
                                                                }
                                                            },
                                                            "Value": {"Literal": {"Value": "'#FEF3C7'"}},
                                                        },
                                                    ]
                                                }
                                            }
                                        }
                                    }
                                }
                            },
                            "selector": {"metadata": "FactReconciliation.severity"},
                        }
                    ]
                },
            ),
        ]
    )

    # Page 6: Drill-Through Order & Payment Detail
    p6_visuals = _header_banner("p6", "Order & Payment Drill-Through Detail", "Right-click any Order ID -> Drill through -> Order Detail") + [
        _table_visual(
            "p6_order_hdr",
            16,
            56,
            1248,
            148,
            20,
            "Selected Order Financial Summary",
            [
                ("FactOrders", "order_id", False),
                ("FactOrders", "source_system", False),
                ("DimCustomer", "customer_name", False),
                ("FactOrders", "order_date", False),
                ("FactOrders", "order_status", False),
                ("FactOrders", "gross_order_value_inr", False),
                ("FactOrders", "successful_paid_inr", False),
                ("FactOrders", "net_paid_revenue_inr", False),
            ],
        ),
        _table_visual(
            "p6_payments",
            16,
            216,
            618,
            236,
            21,
            "Associated Payment Transactions",
            [
                ("FactPayments", "payment_id", False),
                ("FactPayments", "order_reference_raw", False),
                ("FactPayments", "payment_date", False),
                ("FactPayments", "payment_method", False),
                ("FactPayments", "payment_amount", False),
                ("FactPayments", "payment_status", False),
            ],
        ),
        _table_visual(
            "p6_deliveries",
            646,
            216,
            618,
            236,
            22,
            "Associated Delivery Tracking",
            [
                ("FactDeliveries", "delivery_id", False),
                ("FactDeliveries", "courier_partner", False),
                ("FactDeliveries", "dispatch_date", False),
                ("FactDeliveries", "delivery_date", False),
                ("FactDeliveries", "delivery_status", False),
            ],
        ),
        _table_visual(
            "p6_recon",
            16,
            462,
            1248,
            242,
            23,
            "Order Reconciliation Exceptions & Recommended Actions",
            [
                ("FactReconciliation", "issue_id", False),
                ("FactReconciliation", "issue_type", False),
                ("FactReconciliation", "severity", False),
                ("FactReconciliation", "expected_amount", False),
                ("FactReconciliation", "actual_payment_amount", False),
                ("FactReconciliation", "difference_amount", False),
                ("FactReconciliation", "recommended_action", False),
            ],
        ),
    ]

    def _section(ordinal: int, name: str, display_name: str, visuals: list[dict], drill_through: bool = False) -> dict:
        sec_cfg: dict = {"relationships": {}}
        sec_filters = []
        if drill_through:
            sec_cfg["type"] = "Drillthrough"
            sec_filters = [
                {
                    "name": "FilterDrillOrderId",
                    "expression": _col_ref("FactOrders", "order_id"),
                    "type": "Categorical",
                    "howCreated": 3,
                }
            ]
        return {
            "id": ordinal,
            "name": name,
            "displayName": display_name,
            "filters": json.dumps(sec_filters, separators=(",", ":")),
            "ordinal": ordinal,
            "visualContainers": visuals,
            "config": json.dumps(sec_cfg, separators=(",", ":")),
            "displayOption": 1,
            "width": 1280,
            "height": 720,
        }

    report_config = {
        "version": "5.59",
        "themeCollection": {
            "baseTheme": {"name": "CY24SU10", "version": "5.59", "type": 2},
            "customTheme": {"name": "ShopSphere_Enterprise_Theme.json", "version": "5.59", "type": 1},
        },
        "activeSectionIndex": 0,
        "bookmarks": [
            {
                "displayName": "Clear Filters",
                "name": "BookmarkClearFilters",
                "explorationState": {
                    "version": "1.3",
                    "activeSection": "ReportSectionPage1",
                    "sections": {},
                    "objects": {},
                },
                "options": {"applyOnlyToTargetVisuals": False},
            }
        ],
        "defaultDrillFilterOtherVisuals": True,
        "linguisticSchemaSyncVersion": 2,
        "settings": {
            "useNewFilterPaneExperience": True,
            "allowChangeFilterTypes": True,
            "useStylableVisualContainerHeader": True,
            "exportDataMode": 1,
            "defaultFilterPaneDisabled": False,
        },
    }

    report_json = {
        "id": 0,
        "config": json.dumps(report_config, separators=(",", ":")),
        "layoutOptimization": 0,
        "resourcePackages": [
            {
                "resourcePackage": {
                    "disabled": False,
                    "items": [
                        {
                            "name": "ShopSphere_Enterprise_Theme.json",
                            "path": "ShopSphere_Enterprise_Theme.json",
                            "type": 201,
                        }
                    ],
                    "name": "RegisteredResources",
                    "type": 1,
                }
            }
        ],
        "sections": [
            _section(0, "ReportSectionPage1", "1. Executive Overview", p1_visuals),
            _section(1, "ReportSectionPage2", "2. Sales & Product Analytics", p2_visuals),
            _section(2, "ReportSectionPage3", "3. Customer & Geo Analytics", p3_visuals),
            _section(3, "ReportSectionPage4", "4. Payment & Delivery", p4_visuals),
            _section(4, "ReportSectionPage5", "5. Reconciliation Control", p5_visuals),
            _section(5, "ReportSectionDrillOrder", "Order Drill-Through", p6_visuals, drill_through=True),
        ],
    }

    (REP_DIR / "report.json").write_text(json.dumps(report_json, indent=2) + "\n", encoding="utf-8")


def build_pbip() -> Path:
    build_semantic_model()
    build_report()
    pbip_path = POWERBI_DIR / f"{PROJECT_NAME}.pbip"
    pbip_path.write_text(
        json.dumps(
            {
                "$schema": "https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
                "version": "1.0",
                "artifacts": [{"report": {"path": f"{PROJECT_NAME}.Report"}}],
                "settings": {"enableAutoRecovery": True},
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"Generated Power BI Project at: {pbip_path}")
    return pbip_path


if __name__ == "__main__":
    build_pbip()
