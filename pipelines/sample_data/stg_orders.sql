-- models/staging/stg_orders.sql
-- Staging model: cleans and types raw orders from Fivetran ingestion
-- Materialized as VIEW (cheap, always fresh)

WITH source AS (
    SELECT * FROM {{ source('raw', 'orders') }}
),

deduplicated AS (
    -- Remove duplicates introduced by Fivetran upserts
    SELECT *
    FROM source
    QUALIFY ROW_NUMBER() OVER (
        PARTITION BY ORDER_ID
        ORDER BY _LOADED_AT DESC
    ) = 1
),

cleaned AS (
    SELECT
        ORDER_ID::VARCHAR(36)                                   AS order_id,
        CUSTOMER_ID::VARCHAR(36)                                AS customer_id,
        ORDER_DATE::DATE                                        AS order_date,
        UPPER(TRIM(STATUS))                                     AS status,
        COALESCE(TOTAL_AMOUNT, 0)::NUMBER(12,2)                 AS gross_revenue,
        COALESCE(TOTAL_AMOUNT - DISCOUNT_AMOUNT, TOTAL_AMOUNT, 0)::NUMBER(12,2)
                                                                AS net_revenue,
        COALESCE(DISCOUNT_AMOUNT, 0)::NUMBER(10,2)              AS discount_amount,
        UPPER(SHIPPING_COUNTRY)                                 AS country_code,
        STATUS IN ('returned', 'refunded')                      AS is_returned,
        _LOADED_AT                                              AS loaded_at

    FROM deduplicated
    WHERE ORDER_ID IS NOT NULL
      AND CUSTOMER_ID IS NOT NULL
      AND ORDER_DATE IS NOT NULL
)

SELECT * FROM cleaned
