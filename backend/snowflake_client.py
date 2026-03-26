"""
Snowflake Client
Handles real Snowflake connections with a rich mock layer for demos.
"""

import os
import json
import random
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta

try:
    import snowflake.connector
    SNOWFLAKE_AVAILABLE = True
except ImportError:
    SNOWFLAKE_AVAILABLE = False


# ─── Mock Schema (mirrors a real e-commerce + marketing data warehouse) ───────

MOCK_SCHEMA = {
    "ANALYTICS_DB": {
        "RAW": {
            "ORDERS": {
                "columns": [
                    {"name": "ORDER_ID", "type": "VARCHAR(36)", "nullable": False, "primary_key": True},
                    {"name": "CUSTOMER_ID", "type": "VARCHAR(36)", "nullable": False},
                    {"name": "ORDER_DATE", "type": "TIMESTAMP_NTZ", "nullable": False},
                    {"name": "STATUS", "type": "VARCHAR(20)", "nullable": False},
                    {"name": "TOTAL_AMOUNT", "type": "NUMBER(12,2)", "nullable": False},
                    {"name": "DISCOUNT_AMOUNT", "type": "NUMBER(10,2)", "nullable": True},
                    {"name": "SHIPPING_COUNTRY", "type": "VARCHAR(2)", "nullable": True},
                    {"name": "_LOADED_AT", "type": "TIMESTAMP_NTZ", "nullable": False},
                ],
                "row_count": 4_823_019,
                "description": "Raw orders ingested from transactional database via Fivetran",
                "tags": ["raw", "fivetran", "orders"],
            },
            "CUSTOMERS": {
                "columns": [
                    {"name": "CUSTOMER_ID", "type": "VARCHAR(36)", "nullable": False, "primary_key": True},
                    {"name": "EMAIL", "type": "VARCHAR(255)", "nullable": False},
                    {"name": "FIRST_NAME", "type": "VARCHAR(100)", "nullable": True},
                    {"name": "LAST_NAME", "type": "VARCHAR(100)", "nullable": True},
                    {"name": "CREATED_AT", "type": "TIMESTAMP_NTZ", "nullable": False},
                    {"name": "COUNTRY", "type": "VARCHAR(2)", "nullable": True},
                    {"name": "SEGMENT", "type": "VARCHAR(50)", "nullable": True},
                    {"name": "_LOADED_AT", "type": "TIMESTAMP_NTZ", "nullable": False},
                ],
                "row_count": 1_204_831,
                "description": "Raw customer records from CRM",
                "tags": ["raw", "fivetran", "customers"],
            },
            "EVENTS": {
                "columns": [
                    {"name": "EVENT_ID", "type": "VARCHAR(36)", "nullable": False, "primary_key": True},
                    {"name": "CUSTOMER_ID", "type": "VARCHAR(36)", "nullable": True},
                    {"name": "SESSION_ID", "type": "VARCHAR(36)", "nullable": False},
                    {"name": "EVENT_TYPE", "type": "VARCHAR(50)", "nullable": False},
                    {"name": "PAGE_URL", "type": "VARCHAR(2048)", "nullable": True},
                    {"name": "OCCURRED_AT", "type": "TIMESTAMP_NTZ", "nullable": False},
                    {"name": "PROPERTIES", "type": "VARIANT", "nullable": True},
                    {"name": "_LOADED_AT", "type": "TIMESTAMP_NTZ", "nullable": False},
                ],
                "row_count": 89_234_421,
                "description": "Web & app clickstream events from Segment",
                "tags": ["raw", "segment", "events"],
            },
        },
        "STAGING": {
            "STG_ORDERS": {
                "columns": [
                    {"name": "ORDER_ID", "type": "VARCHAR(36)", "nullable": False},
                    {"name": "CUSTOMER_ID", "type": "VARCHAR(36)", "nullable": False},
                    {"name": "ORDER_DATE", "type": "DATE", "nullable": False},
                    {"name": "STATUS", "type": "VARCHAR(20)", "nullable": False},
                    {"name": "GROSS_REVENUE", "type": "NUMBER(12,2)", "nullable": False},
                    {"name": "NET_REVENUE", "type": "NUMBER(12,2)", "nullable": False},
                    {"name": "COUNTRY_CODE", "type": "VARCHAR(2)", "nullable": True},
                    {"name": "IS_RETURNED", "type": "BOOLEAN", "nullable": False},
                ],
                "row_count": 4_822_011,
                "description": "Cleaned and typed orders — deduped, nulls handled",
                "tags": ["staging", "dbt", "orders"],
            },
            "STG_CUSTOMERS": {
                "columns": [
                    {"name": "CUSTOMER_ID", "type": "VARCHAR(36)", "nullable": False},
                    {"name": "EMAIL_HASH", "type": "VARCHAR(64)", "nullable": False},
                    {"name": "FULL_NAME", "type": "VARCHAR(200)", "nullable": True},
                    {"name": "CREATED_DATE", "type": "DATE", "nullable": False},
                    {"name": "COUNTRY_CODE", "type": "VARCHAR(2)", "nullable": True},
                    {"name": "CUSTOMER_SEGMENT", "type": "VARCHAR(50)", "nullable": True},
                ],
                "row_count": 1_204_831,
                "description": "Cleaned customers with PII hashed",
                "tags": ["staging", "dbt", "customers"],
            },
        },
        "MARTS": {
            "FCT_ORDERS": {
                "columns": [
                    {"name": "ORDER_KEY", "type": "NUMBER(38,0)", "nullable": False, "primary_key": True},
                    {"name": "ORDER_ID", "type": "VARCHAR(36)", "nullable": False},
                    {"name": "CUSTOMER_KEY", "type": "NUMBER(38,0)", "nullable": False},
                    {"name": "DATE_KEY", "type": "NUMBER(8,0)", "nullable": False},
                    {"name": "GROSS_REVENUE", "type": "NUMBER(12,2)", "nullable": False},
                    {"name": "NET_REVENUE", "type": "NUMBER(12,2)", "nullable": False},
                    {"name": "DISCOUNT_AMOUNT", "type": "NUMBER(10,2)", "nullable": True},
                    {"name": "ORDER_STATUS", "type": "VARCHAR(20)", "nullable": False},
                    {"name": "IS_FIRST_ORDER", "type": "BOOLEAN", "nullable": False},
                    {"name": "DAYS_TO_SHIP", "type": "NUMBER(5,0)", "nullable": True},
                ],
                "row_count": 4_822_011,
                "description": "Fact table: one row per order. Surrogate keys join to dims.",
                "tags": ["marts", "dbt", "fact", "orders"],
            },
            "DIM_CUSTOMERS": {
                "columns": [
                    {"name": "CUSTOMER_KEY", "type": "NUMBER(38,0)", "nullable": False, "primary_key": True},
                    {"name": "CUSTOMER_ID", "type": "VARCHAR(36)", "nullable": False},
                    {"name": "EMAIL_HASH", "type": "VARCHAR(64)", "nullable": False},
                    {"name": "CUSTOMER_SEGMENT", "type": "VARCHAR(50)", "nullable": True},
                    {"name": "COUNTRY_CODE", "type": "VARCHAR(2)", "nullable": True},
                    {"name": "FIRST_ORDER_DATE", "type": "DATE", "nullable": True},
                    {"name": "LIFETIME_ORDERS", "type": "NUMBER(10,0)", "nullable": False},
                    {"name": "LIFETIME_REVENUE", "type": "NUMBER(14,2)", "nullable": False},
                    {"name": "IS_ACTIVE", "type": "BOOLEAN", "nullable": False},
                ],
                "row_count": 1_204_831,
                "description": "Customer dimension with SCD Type 2 history",
                "tags": ["marts", "dbt", "dimension", "customers"],
            },
            "AGG_DAILY_REVENUE": {
                "columns": [
                    {"name": "REPORT_DATE", "type": "DATE", "nullable": False},
                    {"name": "COUNTRY_CODE", "type": "VARCHAR(2)", "nullable": True},
                    {"name": "CUSTOMER_SEGMENT", "type": "VARCHAR(50)", "nullable": True},
                    {"name": "GROSS_REVENUE", "type": "NUMBER(14,2)", "nullable": False},
                    {"name": "NET_REVENUE", "type": "NUMBER(14,2)", "nullable": False},
                    {"name": "ORDER_COUNT", "type": "NUMBER(12,0)", "nullable": False},
                    {"name": "NEW_CUSTOMER_COUNT", "type": "NUMBER(10,0)", "nullable": False},
                    {"name": "RETURNING_CUSTOMER_COUNT", "type": "NUMBER(10,0)", "nullable": False},
                    {"name": "AVG_ORDER_VALUE", "type": "NUMBER(10,2)", "nullable": False},
                ],
                "row_count": 12_045,
                "description": "Pre-aggregated daily revenue by country & segment — powers dashboards",
                "tags": ["marts", "dbt", "aggregate", "revenue"],
            },
        },
    }
}


class SnowflakeClient:
    """
    Production-ready Snowflake client.
    Falls back to rich mock data when credentials aren't configured.
    """

    def __init__(self):
        self.use_mock = not self._has_credentials()
        self._conn = None

    def _has_credentials(self) -> bool:
        return all([
            os.getenv("SNOWFLAKE_ACCOUNT"),
            os.getenv("SNOWFLAKE_USER"),
            os.getenv("SNOWFLAKE_PASSWORD"),
        ])

    def connect(self):
        if self.use_mock:
            return
        if not SNOWFLAKE_AVAILABLE:
            raise RuntimeError("snowflake-connector-python not installed.")
        self._conn = snowflake.connector.connect(
            account=os.getenv("SNOWFLAKE_ACCOUNT"),
            user=os.getenv("SNOWFLAKE_USER"),
            password=os.getenv("SNOWFLAKE_PASSWORD"),
            database=os.getenv("SNOWFLAKE_DATABASE", "ANALYTICS_DB"),
            warehouse=os.getenv("SNOWFLAKE_WAREHOUSE", "COMPUTE_WH"),
            schema=os.getenv("SNOWFLAKE_SCHEMA", "MARTS"),
            role=os.getenv("SNOWFLAKE_ROLE", "ANALYST"),
        )

    def get_databases(self) -> List[str]:
        if self.use_mock:
            return list(MOCK_SCHEMA.keys())
        cur = self._conn.cursor()
        cur.execute("SHOW DATABASES")
        return [row[1] for row in cur.fetchall()]

    def get_schemas(self, database: str) -> List[str]:
        if self.use_mock:
            return list(MOCK_SCHEMA.get(database, {}).keys())
        cur = self._conn.cursor()
        cur.execute(f"SHOW SCHEMAS IN DATABASE {database}")
        return [row[1] for row in cur.fetchall()]

    def get_tables(self, database: str, schema: str) -> List[Dict]:
        if self.use_mock:
            tables = MOCK_SCHEMA.get(database, {}).get(schema, {})
            return [
                {
                    "name": t,
                    "database": database,
                    "schema": schema,
                    "columns": info["columns"],
                    "row_count": info["row_count"],
                    "description": info["description"],
                    "tags": info["tags"],
                }
                for t, info in tables.items()
            ]
        cur = self._conn.cursor()
        cur.execute(f"SHOW TABLES IN SCHEMA {database}.{schema}")
        rows = cur.fetchall()
        result = []
        for row in rows:
            result.append({
                "name": row[1],
                "database": database,
                "schema": schema,
                "columns": self._get_columns(database, schema, row[1]),
                "row_count": row[5] if len(row) > 5 else None,
                "description": row[10] if len(row) > 10 else "",
                "tags": [],
            })
        return result

    def _get_columns(self, database: str, schema: str, table: str) -> List[Dict]:
        cur = self._conn.cursor()
        cur.execute(f"DESCRIBE TABLE {database}.{schema}.{table}")
        return [
            {"name": row[0], "type": row[1], "nullable": row[3] == "Y"}
            for row in cur.fetchall()
        ]

    def execute_query(self, sql: str, limit: int = 500) -> Dict[str, Any]:
        """Execute SQL and return columns + rows (or mock results)."""
        if self.use_mock:
            return self._mock_query_result(sql, limit)
        try:
            cur = self._conn.cursor()
            cur.execute(sql)
            columns = [desc[0] for desc in cur.description]
            rows = cur.fetchmany(limit)
            return {
                "columns": columns,
                "rows": [list(r) for r in rows],
                "row_count": len(rows),
                "query_id": cur.sfqid,
                "execution_time_ms": 0,
                "credits_used": 0.0,
            }
        except Exception as e:
            return {"error": str(e)}

    def _mock_query_result(self, sql: str, limit: int) -> Dict[str, Any]:
        """Generate plausible mock data based on SQL structure."""
        sql_lower = sql.lower()
        n = min(limit, random.randint(20, 100))

        if "revenue" in sql_lower or "agg_daily" in sql_lower:
            start = datetime(2024, 1, 1)
            columns = ["REPORT_DATE", "GROSS_REVENUE", "NET_REVENUE", "ORDER_COUNT", "AVG_ORDER_VALUE"]
            rows = []
            for i in range(n):
                d = start + timedelta(days=i)
                gross = round(random.uniform(45000, 120000), 2)
                net = round(gross * random.uniform(0.82, 0.93), 2)
                count = random.randint(200, 800)
                rows.append([d.strftime("%Y-%m-%d"), gross, net, count, round(gross / count, 2)])

        elif "customer" in sql_lower:
            columns = ["CUSTOMER_ID", "CUSTOMER_SEGMENT", "COUNTRY_CODE", "LIFETIME_REVENUE", "LIFETIME_ORDERS"]
            segments = ["VIP", "Regular", "At-Risk", "New", "Churned"]
            countries = ["US", "GB", "DE", "CA", "AU", "FR"]
            rows = [
                [
                    f"cust_{i:06d}",
                    random.choice(segments),
                    random.choice(countries),
                    round(random.uniform(50, 15000), 2),
                    random.randint(1, 80),
                ]
                for i in range(n)
            ]

        elif "order" in sql_lower:
            columns = ["ORDER_ID", "ORDER_DATE", "STATUS", "GROSS_REVENUE", "COUNTRY_CODE"]
            statuses = ["completed", "shipped", "pending", "returned", "cancelled"]
            countries = ["US", "GB", "DE", "CA", "AU"]
            rows = [
                [
                    f"ord_{i:08d}",
                    (datetime(2024, 1, 1) + timedelta(days=random.randint(0, 365))).strftime("%Y-%m-%d"),
                    random.choice(statuses),
                    round(random.uniform(15, 800), 2),
                    random.choice(countries),
                ]
                for i in range(n)
            ]

        else:
            columns = ["COL_A", "COL_B", "COL_C", "METRIC"]
            rows = [
                [f"val_{i}", random.choice(["X", "Y", "Z"]), random.randint(1, 100), round(random.random() * 1000, 2)]
                for i in range(n)
            ]

        return {
            "columns": columns,
            "rows": rows,
            "row_count": len(rows),
            "query_id": f"mock_{random.randint(10**9, 10**10)}",
            "execution_time_ms": random.randint(120, 4800),
            "credits_used": round(random.uniform(0.001, 0.08), 5),
            "is_mock": True,
        }

    def get_query_history(self, limit: int = 20) -> List[Dict]:
        if self.use_mock:
            queries = [
                "SELECT * FROM MARTS.AGG_DAILY_REVENUE WHERE REPORT_DATE >= DATEADD('day', -30, CURRENT_DATE())",
                "SELECT CUSTOMER_SEGMENT, COUNT(*) as cnt, SUM(LIFETIME_REVENUE) as ltv FROM MARTS.DIM_CUSTOMERS GROUP BY 1",
                "SELECT c.COUNTRY_CODE, SUM(o.GROSS_REVENUE) FROM MARTS.FCT_ORDERS o JOIN MARTS.DIM_CUSTOMERS c ON o.CUSTOMER_KEY = c.CUSTOMER_KEY GROUP BY 1",
                "SELECT DATE_TRUNC('week', ORDER_DATE), COUNT(*) FROM STAGING.STG_ORDERS GROUP BY 1 ORDER BY 1",
                "SELECT EVENT_TYPE, COUNT(*) FROM RAW.EVENTS WHERE OCCURRED_AT >= DATEADD('day', -7, CURRENT_TIMESTAMP()) GROUP BY 1",
            ]
            return [
                {
                    "query_id": f"mock_{i:010d}",
                    "sql": queries[i % len(queries)],
                    "execution_time_ms": random.randint(200, 8000),
                    "credits_used": round(random.uniform(0.001, 0.15), 5),
                    "rows_produced": random.randint(1, 10000),
                    "executed_at": (datetime.now() - timedelta(hours=random.randint(0, 72))).isoformat(),
                    "status": "SUCCESS",
                    "warehouse": "COMPUTE_WH",
                }
                for i in range(limit)
            ]

    def get_warehouse_usage(self) -> List[Dict]:
        if self.use_mock:
            warehouses = ["COMPUTE_WH", "LOADING_WH", "REPORTING_WH"]
            return [
                {
                    "warehouse_name": wh,
                    "credits_used_today": round(random.uniform(0.5, 12.0), 3),
                    "credits_used_week": round(random.uniform(4.0, 80.0), 3),
                    "avg_query_time_ms": random.randint(800, 5000),
                    "queries_today": random.randint(20, 500),
                    "status": random.choice(["STARTED", "STARTED", "SUSPENDED"]),
                }
                for wh in warehouses
            ]

    def get_schema_ddl(self, database: str, schema: str, table: str) -> str:
        if self.use_mock:
            tbl = MOCK_SCHEMA.get(database, {}).get(schema, {}).get(table)
            if not tbl:
                return "-- Table not found"
            cols = []
            for c in tbl["columns"]:
                nullable = "" if c.get("nullable", True) else " NOT NULL"
                pk = " PRIMARY KEY" if c.get("primary_key") else ""
                cols.append(f"    {c['name']} {c['type']}{nullable}{pk}")
            return (
                f"CREATE OR REPLACE TABLE {database}.{schema}.{table} (\n"
                + ",\n".join(cols)
                + "\n);"
            )
        cur = self._conn.cursor()
        cur.execute(f"SELECT GET_DDL('TABLE', '{database}.{schema}.{table}')")
        return cur.fetchone()[0]


# Singleton
_client: Optional[SnowflakeClient] = None


def get_snowflake_client() -> SnowflakeClient:
    global _client
    if _client is None:
        _client = SnowflakeClient()
    return _client
