import os
import snowflake.connector
from dotenv import load_dotenv

load_dotenv()  # or load from the correct path

# Map table names to their CSV columns (exclude _loaded_at)
COLUMN_MAP = {
    "raw_sales_transactions": [
        "order_id", "order_line_id", "order_date", "customer_id", "product_sku",
        "product_name", "category", "brand", "channel", "region", "store_id",
        "qty", "unit_cost", "unit_price", "discount_pct", "gross_sales",
        "net_sales", "payment_method", "is_returned", "currency"
    ],
    "raw_inventory_snapshots": [
        "snapshot_date", "location_id", "location_type", "product_sku",
        "on_hand_qty", "reserved_qty", "in_transit_qty", "reorder_point",
        "is_stockout", "is_overstock", "days_of_supply", "last_received_date"
    ],
    "raw_customers": [
        "customer_id", "first_name", "last_name", "email", "phone", "gender",
        "birth_date", "region", "city", "acquisition_channel", "registration_date",
        "loyalty_tier", "loyalty_points", "is_active", "preferred_channel"
    ],
    "raw_supply_chain_events": [
        "po_number", "po_date", "supplier_id", "supplier_name", "supplier_country",
        "product_sku", "destination_wh", "qty_ordered", "unit_cost",
        "total_po_value_php", "expected_delivery", "actual_delivery",
        "qty_received", "qty_variance", "lead_time_days", "delay_days",
        "status", "is_delayed"
    ]
}

FILES = {
    "raw_sales_transactions": ("/usr/local/airflow/data/raw_sales.csv", "retail_db", "bronze"),
    "raw_inventory_snapshots": ("/usr/local/airflow/data/raw_inventory.csv", "retail_db", "bronze"),
    "raw_customers": ("/usr/local/airflow/data/raw_customers.csv", "retail_db", "bronze"),
    "raw_supply_chain_events": ("/usr/local/airflow/data/raw_supply_chain.csv", "retail_db", "bronze"),
}

conn = snowflake.connector.connect(
    account=os.getenv("SNOWFLAKE_ACCOUNT"),
    user=os.getenv("SNOWFLAKE_USER"),
    password=os.getenv("SNOWFLAKE_PASSWORD"),
    warehouse=os.getenv("SNOWFLAKE_WAREHOUSE"),
    role=os.getenv("SNOWFLAKE_ROLE"),
    database="retail_db",
    schema="bronze",
)
cur = conn.cursor()

# Create stage once
cur.execute("""
    CREATE STAGE IF NOT EXISTS bronze_stage
    COMMENT = 'Internal stage for bronze CSV ingestion'
""")

for table_name, (filepath, db, schema) in FILES.items():
    abs_path = os.path.abspath(filepath)
    csv_filename = os.path.basename(filepath)

    # 1. Upload file
    cur.execute(f"""
        PUT file://{abs_path} @bronze_stage 
        OVERWRITE=TRUE AUTO_COMPRESS=TRUE
    """)
    print(f"  ✓ PUT {csv_filename} → @bronze_stage")

    # 2. COPY with explicit column list (so _loaded_at uses DEFAULT)
    columns = ", ".join(COLUMN_MAP[table_name])

    cur.execute(f"""
        COPY INTO {db}.{schema}.{table_name} ({columns})
        FROM @bronze_stage/{csv_filename}
        FILE_FORMAT = (
            TYPE = CSV
            SKIP_HEADER = 1
            FIELD_OPTIONALLY_ENCLOSED_BY = '"'
            EMPTY_FIELD_AS_NULL = TRUE
            NULL_IF = ('NULL', 'null', '')
        )
        ON_ERROR = CONTINUE
    """)
    print(f"  ✓ COPY INTO {table_name} (with default _loaded_at)")

conn.close()
print("✅ Bronze load complete - _loaded_at should now be populated via DEFAULT")
