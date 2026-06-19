-- models/staging/stg_inventory.sql
WITH source AS (
    SELECT *
    FROM {{ source('bronze', 'raw_inventory_snapshots') }}
),
cleaned AS (
    SELECT
        CAST(snapshot_date AS DATE)                  AS snapshot_date,
        UPPER(TRIM(location_id))                     AS location_id,
        location_type,
        UPPER(TRIM(product_sku))                     AS product_sku,
        on_hand_qty,
        reserved_qty,
        in_transit_qty,
        reorder_point,
        is_stockout,
        is_overstock,
        days_of_supply,
        CAST(last_received_date AS DATE)             AS last_received_date,
        _loaded_at
    FROM source
    WHERE product_sku IS NOT NULL

)
SELECT * FROM cleaned