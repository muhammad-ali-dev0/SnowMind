-- ============================================================
-- SnowMind — Advanced Snowflake SQL Pattern Library
-- Demonstrates deep Snowflake expertise
-- ============================================================


-- ─── 1. SEMI-STRUCTURED DATA (VARIANT) ──────────────────────
-- Parsing nested JSON from Segment clickstream events
SELECT
    e.EVENT_ID,
    e.EVENT_TYPE,
    e.OCCURRED_AT,
    e.PROPERTIES:page_title::STRING                    AS page_title,
    e.PROPERTIES:referrer::STRING                      AS referrer,
    e.PROPERTIES:utm_source::STRING                    AS utm_source,
    e.PROPERTIES:revenue::NUMBER(10,2)                 AS purchase_revenue,
    -- Nested array: flatten product items in a purchase event
    item.value:product_id::STRING                      AS product_id,
    item.value:quantity::INT                           AS quantity,
    item.value:price::NUMBER(10,2)                     AS unit_price

FROM ANALYTICS_DB.RAW.EVENTS e,
     LATERAL FLATTEN(input => e.PROPERTIES:items) item   -- FLATTEN nested array

WHERE e.EVENT_TYPE = 'Order Completed'
  AND e.OCCURRED_AT >= DATEADD('day', -30, CURRENT_TIMESTAMP())
;


-- ─── 2. WINDOW FUNCTIONS + QUALIFY ──────────────────────────
-- Customer purchase frequency bands with QUALIFY (Snowflake-native)
SELECT
    c.CUSTOMER_ID,
    c.CUSTOMER_SEGMENT,
    COUNT(o.ORDER_KEY)                                 AS order_count,
    SUM(o.GROSS_REVENUE)                               AS lifetime_revenue,
    AVG(o.GROSS_REVENUE)                               AS avg_order_value,

    -- Percentile rank within segment
    PERCENT_RANK() OVER (
        PARTITION BY c.CUSTOMER_SEGMENT
        ORDER BY SUM(o.GROSS_REVENUE)
    )                                                  AS revenue_percentile,

    -- Running total within segment
    SUM(SUM(o.GROSS_REVENUE)) OVER (
        PARTITION BY c.CUSTOMER_SEGMENT
        ORDER BY SUM(o.GROSS_REVENUE) DESC
        ROWS UNBOUNDED PRECEDING
    )                                                  AS running_segment_revenue

FROM ANALYTICS_DB.MARTS.DIM_CUSTOMERS c
JOIN ANALYTICS_DB.MARTS.FCT_ORDERS o
    ON c.CUSTOMER_KEY = o.CUSTOMER_KEY
GROUP BY 1, 2

-- QUALIFY filters on window functions without a subquery (Snowflake-specific)
QUALIFY revenue_percentile >= 0.9   -- top 10% per segment
;


-- ─── 3. TIME SERIES — ZERO-FILL GAPS ────────────────────────
-- Daily revenue with no missing dates (using GENERATOR)
WITH date_spine AS (
    SELECT
        DATEADD('day', SEQ4(), '2024-01-01'::DATE) AS report_date
    FROM TABLE(GENERATOR(ROWCOUNT => 365))          -- Snowflake table function
    WHERE report_date <= CURRENT_DATE()
),

daily_revenue AS (
    SELECT
        REPORT_DATE,
        SUM(GROSS_REVENUE) AS gross_revenue,
        COUNT(*)           AS order_count
    FROM ANALYTICS_DB.MARTS.AGG_DAILY_REVENUE
    GROUP BY 1
)

SELECT
    d.report_date,
    COALESCE(r.gross_revenue, 0)  AS gross_revenue,
    COALESCE(r.order_count, 0)    AS order_count,
    -- 7-day moving average
    AVG(COALESCE(r.gross_revenue, 0)) OVER (
        ORDER BY d.report_date
        ROWS BETWEEN 6 PRECEDING AND CURRENT ROW
    )                             AS revenue_7d_avg

FROM date_spine d
LEFT JOIN daily_revenue r ON d.report_date = r.report_date
ORDER BY 1
;


-- ─── 4. INCREMENTAL MERGE PATTERN ───────────────────────────
-- Production-grade MERGE for incremental loads
MERGE INTO ANALYTICS_DB.MARTS.FCT_ORDERS AS target
USING (
    -- Source: only new/changed records from staging
    SELECT *
    FROM ANALYTICS_DB.STAGING.STG_ORDERS
    WHERE loaded_at >= (
        SELECT COALESCE(MAX(loaded_at), '1900-01-01')
        FROM ANALYTICS_DB.MARTS.FCT_ORDERS
    )
) AS source
ON target.order_id = source.order_id

WHEN MATCHED AND (
    target.status        != source.status
    OR target.net_revenue != source.net_revenue
) THEN UPDATE SET
    target.status       = source.status,
    target.net_revenue  = source.net_revenue,
    target.loaded_at    = source.loaded_at

WHEN NOT MATCHED THEN INSERT (
    order_id, customer_id, order_date, status,
    gross_revenue, net_revenue, loaded_at
)
VALUES (
    source.order_id, source.customer_id, source.order_date, source.status,
    source.gross_revenue, source.net_revenue, source.loaded_at
)
;


-- ─── 5. DYNAMIC DATA MASKING ────────────────────────────────
-- Snowflake policy to mask PII for non-privileged roles
CREATE OR REPLACE MASKING POLICY email_mask AS (val STRING) RETURNS STRING ->
    CASE
        WHEN CURRENT_ROLE() IN ('DATA_ENGINEER', 'ADMIN') THEN val
        ELSE REGEXP_REPLACE(val, '.+@', '****@')   -- mask username, keep domain
    END
;

ALTER TABLE ANALYTICS_DB.RAW.CUSTOMERS
    MODIFY COLUMN EMAIL
    SET MASKING POLICY email_mask
;


-- ─── 6. CLUSTERING ANALYSIS ─────────────────────────────────
-- Check if FCT_ORDERS benefits from a clustering key
SELECT
    SYSTEM$CLUSTERING_INFORMATION(
        'ANALYTICS_DB.MARTS.FCT_ORDERS',
        '(DATE_TRUNC(''month'', ORDER_DATE), COUNTRY_CODE)'
    )::VARIANT AS clustering_info
;

-- Apply clustering key (async, runs in background)
ALTER TABLE ANALYTICS_DB.MARTS.FCT_ORDERS
    CLUSTER BY (DATE_TRUNC('month', ORDER_DATE), COUNTRY_CODE)
;


-- ─── 7. RESULT_SCAN — REUSE LAST QUERY ──────────────────────
-- Execute expensive query once, reuse without recomputing
SELECT customer_segment, SUM(gross_revenue)
FROM ANALYTICS_DB.MARTS.FCT_ORDERS o
JOIN ANALYTICS_DB.MARTS.DIM_CUSTOMERS c ON o.customer_key = c.customer_key
GROUP BY 1;

-- Reference the result of the above query (cached for 24hrs)
SELECT * FROM TABLE(RESULT_SCAN(LAST_QUERY_ID()))
WHERE SUM_GROSS_REVENUE > 500000
;


-- ─── 8. SNOWPARK-STYLE PYTHON UDF ───────────────────────────
-- Register a Python UDF for ML scoring directly in Snowflake
CREATE OR REPLACE FUNCTION analytics_db.marts.predict_churn_risk(
    recency_days     FLOAT,
    frequency        FLOAT,
    monetary_value   FLOAT
)
RETURNS FLOAT
LANGUAGE PYTHON
RUNTIME_VERSION = '3.11'
PACKAGES = ('scikit-learn', 'numpy')
HANDLER = 'predict'
AS $$
import numpy as np

def predict(recency_days, frequency, monetary_value):
    # Simplified RFM churn scoring (replace with real model in production)
    r_score = max(0, 1 - (recency_days / 365))   # recency decay
    f_score = min(1, frequency / 50)              # frequency cap at 50
    m_score = min(1, monetary_value / 5000)       # monetary cap at $5k
    rfm = (r_score * 0.5 + f_score * 0.3 + m_score * 0.2)
    churn_risk = round(1 - rfm, 4)
    return float(churn_risk)
$$;

-- Use the UDF in a query
SELECT
    c.CUSTOMER_ID,
    c.CUSTOMER_SEGMENT,
    DATEDIFF('day', MAX(o.ORDER_DATE), CURRENT_DATE())  AS recency_days,
    COUNT(o.ORDER_KEY)                                   AS frequency,
    SUM(o.GROSS_REVENUE)                                 AS monetary_value,
    ANALYTICS_DB.MARTS.PREDICT_CHURN_RISK(
        DATEDIFF('day', MAX(o.ORDER_DATE), CURRENT_DATE()),
        COUNT(o.ORDER_KEY),
        SUM(o.GROSS_REVENUE)
    )                                                    AS churn_risk_score
FROM ANALYTICS_DB.MARTS.DIM_CUSTOMERS c
JOIN ANALYTICS_DB.MARTS.FCT_ORDERS o ON c.CUSTOMER_KEY = o.CUSTOMER_KEY
WHERE c.IS_ACTIVE = TRUE
GROUP BY 1, 2
ORDER BY churn_risk_score DESC
;
