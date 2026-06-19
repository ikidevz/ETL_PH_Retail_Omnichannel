-- models/marts/reporting/rpt_daily_sales.sql
--
-- Grain: 1 row per date per channel
-- Powers: Daily Revenue Trend + Sales by Channel dashboard charts

WITH sales AS (
    SELECT * FROM {{ ref('fct_sales') }}
),

dates AS (
    SELECT * FROM {{ ref('dim_date') }}
),

stores AS (
    SELECT * FROM {{ ref('dim_store') }}
)

SELECT
    s.date_key,
    d.year,
    d.quarter,
    d.month_num,
    d.month_name,
    d.is_ph_holiday,
    d.is_sale_season,

    st.channel_nk                           AS channel,
    st.store_type,

    COUNT(DISTINCT s.order_id)              AS total_orders,
    COUNT(*)                                AS total_lines,
    SUM(s.qty_sold)                         AS total_qty_sold,
    SUM(s.gross_sales)                      AS total_gross_sales,
    SUM(s.net_sales)                        AS total_net_sales,
    SUM(s.discount_amount)                  AS total_discount_amount,
    ROUND(
        AVG(CASE WHEN s.is_returned THEN 1.0 ELSE 0.0 END), 4
    )                                       AS return_rate

FROM sales s

LEFT JOIN dates d
    ON s.date_key = d.date_key

LEFT JOIN stores st
    ON s.store_key = st.store_key

GROUP BY
    s.date_key,
    d.year,
    d.quarter,
    d.month_num,
    d.month_name,
    d.is_ph_holiday,
    d.is_sale_season,
    st.channel_nk,
    st.store_type