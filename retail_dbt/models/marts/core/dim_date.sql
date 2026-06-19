-- models/marts/core/dim_date.sql

SELECT
    date_key,
    day_of_week_num,
    day_of_week_name,
    day_of_month,
    week_of_year,
    month_num,
    month_name,
    quarter,
    year,
    is_weekend,
    is_ph_holiday,
    is_sale_season
FROM {{ source('gold', 'dim_date') }}