-- models/staging/stg_sales.sql
WITH source AS (
    SELECT * FROM {{ source('bronze', 'raw_sales_transactions') }}
),
cleaned AS (
    SELECT
        order_id,
        order_line_id,
        CAST(order_date AS DATE)                      AS order_date,
        UPPER(TRIM(customer_id))                      AS customer_id,
        UPPER(TRIM(product_sku))                      AS product_sku,
        TRIM(product_name)                            AS product_name,
        TRIM(category)                                AS category,
        TRIM(brand)                                   AS brand,
        TRIM(channel)                                 AS channel,
        TRIM(region)                                  AS region,
        store_id,
        qty,
        unit_cost,
        unit_price,
        discount_pct,
        gross_sales,

        ROUND(unit_price * qty * (1 - discount_pct / 100), 2) AS net_sales,

        CASE 
            WHEN UPPER(TRIM(payment_method)) IN ('CASH ON DELIVERY', 'COD', 'CASHONDELIVERY', 'C.O.D.') 
                THEN 'Cash on Delivery (COD)'
            WHEN UPPER(TRIM(payment_method)) IN ('CREDIT CARD', 'CREDITCARD', 'CC', 'VISA', 'MASTERCARD') 
                THEN 'Credit Card'
            WHEN UPPER(TRIM(payment_method)) IN ('DEBIT CARD', 'DEBITCARD', 'DEBIT') 
                THEN 'Debit Card'
            WHEN UPPER(TRIM(payment_method)) IN ('BANK TRANSFER', 'BANKTRANSFER', 'BANK') 
                THEN 'Bank Transfer'
            WHEN UPPER(TRIM(payment_method)) IN ('ONLINE BANKING', 'ONLINEBANKING', 'ONLINE BANK') 
                THEN 'Online Banking'
            ELSE TRIM(payment_method)
        END                                           AS payment_method,

        is_returned,
        currency,
        _loaded_at

    FROM source

    WHERE order_id IS NOT NULL
      AND order_date IS NOT NULL
      AND qty > 0
)
SELECT * FROM cleaned