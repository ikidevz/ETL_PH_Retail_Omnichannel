-- models/marts/core/fct_supply_chain.sql

WITH po AS (
    SELECT *
    FROM {{ ref('stg_supply_chain') }}
),

products AS (
    SELECT *
    FROM {{ ref('dim_product') }}
),

suppliers AS (
    SELECT *
    FROM {{ ref('dim_supplier') }}
)

SELECT
    po.po_number,

    d.date_key,
    p.product_key,
    s.supplier_key,

    po.destination_wh,

    po.qty_ordered,
    po.qty_received,
    po.qty_variance,

    po.unit_cost,
    po.total_po_value_php,

    po.lead_time_days,
    po.delay_days,

    po.status,
    po.is_delayed,

    po._loaded_at

FROM po

LEFT JOIN {{ ref('dim_date') }} d
    ON po.po_date = d.date_key

LEFT JOIN products p
    ON po.product_sku = p.sku_nk

LEFT JOIN suppliers s
    ON po.supplier_id = s.supplier_id_nk