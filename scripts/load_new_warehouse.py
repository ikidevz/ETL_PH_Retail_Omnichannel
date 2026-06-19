# scripts/init_snowflake.py
#
# One-time idempotent setup for Snowflake.
# Creates warehouse, database, schemas, and bronze tables with proper data types.

import os
import snowflake.connector
from dotenv import load_dotenv

load_dotenv()  # Adjust path if needed (e.g. "../portfolio-infra/.env")


def init_snowflake():
    conn = snowflake.connector.connect(
        account=os.getenv("SNOWFLAKE_ACCOUNT"),
        user=os.getenv("SNOWFLAKE_USER"),
        password=os.getenv("SNOWFLAKE_PASSWORD"),
        role=os.getenv("SNOWFLAKE_ROLE"),
    )
    cur = conn.cursor()

    try:
        cur.execute("USE ROLE SYSADMIN")

        # ------------------------------------------------------------------
        # 1. Warehouse
        # ------------------------------------------------------------------
        cur.execute("""
            CREATE WAREHOUSE IF NOT EXISTS portfolio_wh
              WAREHOUSE_SIZE = 'X-SMALL'
              AUTO_SUSPEND   = 60
              AUTO_RESUME    = TRUE
              COMMENT        = 'Shared warehouse for all portfolio projects'
        """)
        cur.execute("USE WAREHOUSE portfolio_wh")

        # ------------------------------------------------------------------
        # 2. Database & Schemas
        # ------------------------------------------------------------------
        cur.execute("CREATE DATABASE IF NOT EXISTS retail_db")
        cur.execute("USE DATABASE retail_db")

        cur.execute("CREATE SCHEMA IF NOT EXISTS bronze")
        cur.execute("CREATE SCHEMA IF NOT EXISTS silver")
        cur.execute("CREATE SCHEMA IF NOT EXISTS gold")

        # ------------------------------------------------------------------
        # 3. Bronze Tables with Proper Data Types
        # ------------------------------------------------------------------

        # raw_sales_transactions
        cur.execute("""
            CREATE TABLE IF NOT EXISTS bronze.raw_sales_transactions (
                order_id          VARCHAR(100),
                order_line_id     VARCHAR(100),
                order_date        DATE,
                customer_id       VARCHAR(50),
                product_sku       VARCHAR(50),
                product_name      VARCHAR(255),
                category          VARCHAR(100),
                brand             VARCHAR(100),
                channel           VARCHAR(100),
                region            VARCHAR(50),
                store_id          VARCHAR(50),
                qty               INTEGER,
                unit_cost         NUMERIC(12,2),
                unit_price        NUMERIC(12,2),
                discount_pct      NUMERIC(5,2),
                gross_sales       NUMERIC(14,2),
                net_sales         NUMERIC(14,2),
                payment_method    VARCHAR(50),
                is_returned       BOOLEAN,
                currency          VARCHAR(10),
                _loaded_at        TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
            )
        """)
        print("  ✓ bronze.raw_sales_transactions")

        # raw_inventory_snapshots
        cur.execute("""
            CREATE TABLE IF NOT EXISTS bronze.raw_inventory_snapshots (
                snapshot_date       DATE,
                location_id         VARCHAR(50),
                location_type       VARCHAR(20),
                product_sku         VARCHAR(50),
                on_hand_qty         INTEGER,
                reserved_qty        INTEGER,
                in_transit_qty      INTEGER,
                reorder_point       INTEGER,
                is_stockout         BOOLEAN,
                is_overstock        BOOLEAN,
                days_of_supply      NUMERIC(10,1),
                last_received_date  DATE,
                _loaded_at          TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
            )
        """)
        print("  ✓ bronze.raw_inventory_snapshots")

        # raw_customers
        cur.execute("""
            CREATE TABLE IF NOT EXISTS bronze.raw_customers (
                customer_id          VARCHAR(50),
                first_name           VARCHAR(100),
                last_name            VARCHAR(100),
                email                VARCHAR(255),
                phone                VARCHAR(50),
                gender               VARCHAR(20),
                birth_date           DATE,
                region               VARCHAR(50),
                city                 VARCHAR(100),
                acquisition_channel  VARCHAR(100),
                registration_date    DATE,
                loyalty_tier         VARCHAR(50),
                loyalty_points       INTEGER,
                is_active            BOOLEAN,
                preferred_channel    VARCHAR(50),
                _loaded_at           TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
            )
        """)
        print("  ✓ bronze.raw_customers")

        # raw_supply_chain_events
        cur.execute("""
            CREATE TABLE IF NOT EXISTS bronze.raw_supply_chain_events (
                po_number            VARCHAR(100),
                po_date              DATE,
                supplier_id          VARCHAR(50),
                supplier_name        VARCHAR(255),
                supplier_country     VARCHAR(50),
                product_sku          VARCHAR(50),
                destination_wh       VARCHAR(50),
                qty_ordered          INTEGER,
                unit_cost            NUMERIC(12,2),
                total_po_value_php   NUMERIC(18,2),
                expected_delivery    DATE,
                actual_delivery      DATE,
                qty_received         INTEGER,
                qty_variance         INTEGER,
                lead_time_days       INTEGER,
                delay_days           INTEGER,
                status               VARCHAR(50),
                is_delayed           BOOLEAN,
                _loaded_at           TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
            )
        """)
        print("  ✓ bronze.raw_supply_chain_events")

        print("\n✅ Snowflake initialization completed successfully!")
        print("   All bronze tables created with proper data types.")

    finally:
        cur.close()
        conn.close()


if __name__ == "__main__":
    init_snowflake()
