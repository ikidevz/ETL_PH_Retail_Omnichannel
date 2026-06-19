-- models/staging/stg_customers.sql
WITH source AS (
    SELECT *
    FROM {{ source('bronze', 'raw_customers') }}
),
cleaned AS (
    SELECT
        UPPER(TRIM(customer_id))                     AS customer_id,
        first_name,
        last_name,
        LOWER(TRIM(email))                           AS email,
        phone,
        gender,
        CAST(birth_date AS DATE)                     AS birth_date,
        UPPER(region)                                AS region,
        city,
        acquisition_channel,
        CAST(registration_date AS DATE)              AS registration_date,
        loyalty_tier,
        loyalty_points,
        is_active,
        preferred_channel,
        _loaded_at
    FROM source
    WHERE customer_id IS NOT NULL
),
deduped AS (
    SELECT *
    FROM cleaned
    QUALIFY ROW_NUMBER() OVER (
        PARTITION BY customer_id
        ORDER BY _loaded_at DESC
    ) = 1
)
SELECT * FROM deduped