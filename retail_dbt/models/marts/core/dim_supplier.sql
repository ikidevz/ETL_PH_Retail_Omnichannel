-- models/marts/core/dim_supplier.sql

WITH source AS (
    SELECT * FROM {{ ref('stg_supply_chain') }}
),

aggregated AS (
    SELECT
        supplier_id,
        supplier_name,
        supplier_country,
        AVG(lead_time_days) AS avg_lead_time_days

    FROM source

    GROUP BY
        supplier_id,
        supplier_name,
        supplier_country
)

SELECT
    {{ dbt_utils.generate_surrogate_key(['supplier_id']) }}
                                        AS supplier_key,
    supplier_id                         AS supplier_id_nk,
    supplier_name,
    supplier_country,

    CASE
        WHEN avg_lead_time_days <= 14 THEN 'FAST'
        WHEN avg_lead_time_days <= 30 THEN 'STANDARD'
        ELSE 'LONG'
    END                                 AS lead_time_tier

FROM aggregated