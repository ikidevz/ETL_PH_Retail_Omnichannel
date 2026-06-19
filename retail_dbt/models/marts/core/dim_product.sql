-- models/marts/core/dim_product.sql
WITH source AS (
    SELECT * FROM {{ ref('stg_sales') }}
),
products AS (
    SELECT
        product_sku,
        -- Pick the most recent name/category/brand for this SKU
        MAX(product_name)   AS product_name,
        MAX(category)       AS category,
        MAX(brand)          AS brand,
        MIN(unit_cost)      AS unit_cost
    FROM source
    GROUP BY product_sku
)
SELECT
    {{ dbt_utils.generate_surrogate_key(['product_sku']) }}
                                        AS product_key,
    product_sku                         AS sku_nk,
    product_name,
    category,
    brand,
    unit_cost
FROM products