-- models/marts/core/fct_sales.sql

{{
  config(
    materialized='incremental',
    unique_key='order_line_id',
    on_schema_change='sync_all_columns'
  )
}}

WITH sales AS (
    SELECT * FROM {{ ref('stg_sales') }}
),

customers AS (
    SELECT * FROM {{ ref('dim_customer') }}
),

products AS (
    SELECT * FROM {{ ref('dim_product') }}
),

stores AS (
    SELECT * FROM {{ ref('dim_store') }}
)

SELECT
    s.order_id,
    s.order_line_id,

    d.date_key,
    COALESCE(c.customer_key, '-1')          AS customer_key,
    p.product_key,
    st.store_key,

    s.qty                                   AS qty_sold,
    s.unit_cost,
    s.unit_price,
    s.discount_pct,

    s.gross_sales,
    s.net_sales,
    s.gross_sales - s.net_sales             AS discount_amount,

    s.payment_method,
    s.is_returned,

    s._loaded_at

FROM sales s
LEFT JOIN {{ ref('dim_date') }} d
    ON s.order_date = d.date_key

LEFT JOIN customers c
    ON s.customer_id = c.customer_id_nk

LEFT JOIN products p
    ON s.product_sku = p.sku_nk

LEFT JOIN stores st
    ON COALESCE(s.store_id, s.channel) = st.store_channel_nk

{% if is_incremental() %}
WHERE s._loaded_at > (SELECT MAX(_loaded_at) FROM {{ this }})
{% endif %}