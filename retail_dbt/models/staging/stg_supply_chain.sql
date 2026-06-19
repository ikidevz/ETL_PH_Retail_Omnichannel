-- models/staging/stg_supply_chain.sql
WITH source AS (
    SELECT *
    FROM {{ source('bronze', 'raw_supply_chain_events') }}
),
cleaned AS (
    SELECT
        po_number,
        CAST(po_date AS DATE)                        AS po_date,
        UPPER(TRIM(supplier_id))                     AS supplier_id,
        supplier_name,
        supplier_country,
        UPPER(TRIM(product_sku))                     AS product_sku,
        destination_wh,
        qty_ordered,
        unit_cost,
        total_po_value_php,
        CAST(expected_delivery AS DATE)              AS expected_delivery,
        CAST(actual_delivery AS DATE)                AS actual_delivery,
        qty_received,
        COALESCE(qty_variance, qty_ordered - COALESCE(qty_received, 0))
                                                     AS qty_variance,
        GREATEST(COALESCE(lead_time_days, 1), 1)     AS lead_time_days,
        COALESCE(delay_days, 0)                      AS delay_days,
        status,
        is_delayed,
        _loaded_at
    FROM source
    WHERE po_number IS NOT NULL
),
deduped AS (
    SELECT *
    FROM cleaned
    QUALIFY ROW_NUMBER() OVER (
        PARTITION BY po_number
        ORDER BY _loaded_at DESC
    ) = 1
)
SELECT * FROM deduped