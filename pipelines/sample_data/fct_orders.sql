-- models/marts/core/fct_orders.sql
-- Fact table: one row per order with surrogate keys
-- Incremental: merges on order_id, handles late-arriving updates

{{
    config(
        materialized='incremental',
        unique_key='order_id',
        incremental_strategy='merge',
        cluster_by=['DATE_TRUNC(\'month\', order_date)', 'country_code'],
        tags=['daily', 'core']
    )
}}

WITH orders AS (
    SELECT * FROM {{ ref('stg_orders') }}
    {% if is_incremental() %}
        -- Only process records loaded in the last 3 days (handles late arrivals)
        WHERE loaded_at >= DATEADD('day', -3, CURRENT_TIMESTAMP())
    {% endif %}
),

customers AS (
    SELECT * FROM {{ ref('stg_customers') }}
),

-- Surrogate key generation using MD5 hash (deterministic, reproducible)
with_surrogate_keys AS (
    SELECT
        {{ dbt_utils.generate_surrogate_key(['o.order_id']) }}     AS order_key,
        {{ dbt_utils.generate_surrogate_key(['o.customer_id']) }}  AS customer_key,
        TO_NUMBER(TO_CHAR(o.order_date, 'YYYYMMDD'))               AS date_key,

        o.order_id,
        o.customer_id,
        o.order_date,
        o.status                                                   AS order_status,
        o.gross_revenue,
        o.net_revenue,
        o.discount_amount,
        o.country_code,
        o.is_returned,

        -- First-order flag using window function
        ROW_NUMBER() OVER (
            PARTITION BY o.customer_id
            ORDER BY o.order_date ASC, o.order_id ASC
        ) = 1                                                      AS is_first_order,

        -- Days since customer's previous order
        DATEDIFF(
            'day',
            LAG(o.order_date) OVER (
                PARTITION BY o.customer_id
                ORDER BY o.order_date ASC
            ),
            o.order_date
        )                                                          AS days_since_prior_order,

        o.loaded_at

    FROM orders o
)

SELECT * FROM with_surrogate_keys
