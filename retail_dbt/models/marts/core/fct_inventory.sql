-- models/marts/core/fct_inventory.sql

WITH inventory AS (
    SELECT * FROM {{ ref('stg_inventory') }}
),

products AS (
    SELECT * FROM {{ ref('dim_product') }}
),

stores AS (
    SELECT * FROM {{ ref('dim_store') }}
)

SELECT
    d.date_key,
    p.product_key,

    COALESCE(st.store_key, 'UNKNOWN')   AS store_key,
    i.location_id,
    i.location_type,

    i.on_hand_qty,
    i.reserved_qty,
    i.in_transit_qty,
    i.reorder_point,
    i.days_of_supply,

    i.is_stockout,
    i.is_overstock,

    i._loaded_at

FROM inventory i

LEFT JOIN {{ ref('dim_date') }} d
    ON i.snapshot_date = d.date_key

LEFT JOIN products p
    ON i.product_sku = p.sku_nk

LEFT JOIN stores st
    ON i.location_id = st.store_id_nk