-- models/marts/reporting/rpt_inventory_health.sql
--
-- Grain: 1 row per SKU per location (latest snapshot only)
-- Powers: Inventory Days of Supply dashboard chart

WITH latest_snapshot AS (
    -- Pull only the most recent snapshot date per SKU per location
    -- to keep the report current without double-counting historical rows
    SELECT
        location_id,
        product_key,
        MAX(date_key)   AS latest_date

    FROM {{ ref('fct_inventory') }}

    GROUP BY
        location_id,
        product_key
),

inventory AS (
    SELECT
        i.date_key,
        i.location_id,
        i.location_type,
        i.product_key,
        i.on_hand_qty,
        i.reserved_qty,
        i.in_transit_qty,
        i.reorder_point,
        i.days_of_supply,
        i.is_stockout,
        i.is_overstock

    FROM {{ ref('fct_inventory') }} i

    INNER JOIN latest_snapshot ls
        ON  i.location_id  = ls.location_id
        AND i.product_key  = ls.product_key
        AND i.date_key     = ls.latest_date
),

products AS (
    SELECT * FROM {{ ref('dim_product') }}
)

SELECT
    i.date_key                          AS snapshot_date,
    i.location_id,
    i.location_type,

    p.sku_nk,
    p.product_name,
    p.category,
    p.brand,

    i.on_hand_qty,
    i.reserved_qty,
    i.in_transit_qty,
    i.reorder_point,
    i.days_of_supply,
    i.is_stockout,
    i.is_overstock,

    CASE
        WHEN i.is_stockout              THEN 'STOCKOUT'
        WHEN i.is_overstock             THEN 'OVERSTOCK'
        WHEN i.on_hand_qty <= i.reorder_point THEN 'LOW'
        ELSE                                 'HEALTHY'
    END                                 AS health_status

FROM inventory i

LEFT JOIN products p
    ON i.product_key = p.product_key