-- models/marts/core/dim_store.sql
WITH source AS (
    SELECT
        store_id,
        channel,
        region
    FROM {{ ref('stg_sales') }}
),
classified AS (
    SELECT
        store_id,
        channel,
        region,
        CASE
            WHEN channel LIKE 'In-Store%' THEN 'PHYSICAL'
            ELSE 'ONLINE'
        END                             AS store_type,
        CASE
            WHEN channel LIKE 'In-Store%' THEN store_id
            ELSE channel
        END                             AS store_channel_nk
    FROM source
),
deduped AS (
    SELECT
        store_channel_nk,
        store_id,
        channel,
        store_type,
        region
    FROM classified
    QUALIFY ROW_NUMBER() OVER (
        PARTITION BY store_channel_nk
        ORDER BY region
    ) = 1
)
SELECT
    {{ dbt_utils.generate_surrogate_key(['store_channel_nk']) }}
                                        AS store_key,
    store_channel_nk,
    store_id                            AS store_id_nk,
    channel                             AS channel_nk,
    store_type,
    region
FROM deduped