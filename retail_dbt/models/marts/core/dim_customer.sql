-- models/marts/core/dim_customer.sql

WITH unknown_customer AS (
    SELECT
        '-1'                    AS customer_key,
        'UNKNOWN'               AS customer_id_nk,
        'Unknown'               AS loyalty_tier,
        'Unknown'               AS region,
        'Unknown'               AS city,
        NULL                    AS acquisition_channel,
        'Unknown'               AS preferred_channel,
        TRUE                    AS is_active
),

main_customers AS (
    SELECT
        {{ dbt_utils.generate_surrogate_key(['customer_id']) }} AS customer_key,
        customer_id                         AS customer_id_nk,
        loyalty_tier,
        region,
        city,
        acquisition_channel,
        preferred_channel,
        is_active
    FROM {{ ref('stg_customers') }}
)

SELECT * FROM unknown_customer
UNION ALL
SELECT * FROM main_customers