"""
LLM Service
Integrates with OpenAI / Anthropic to power:
  - Natural Language → SQL
  - SQL Optimization
  - Schema Analysis
  - Pipeline Generation
  - Data Chat
"""

import os
import json
import re
from typing import List, Dict, Optional
from openai import AsyncOpenAI

# Falls back gracefully to Anthropic SDK or mock responses when no key set.
try:
    import anthropic as _anthropic
    HAS_ANTHROPIC = True
except ImportError:
    HAS_ANTHROPIC = False


SNOWFLAKE_SQL_SYSTEM = """You are a senior Snowflake SQL expert and data engineer.
You write precise, performant Snowflake SQL that follows best practices:
- Use QUALIFY instead of nested subqueries for window function filters
- Leverage Snowflake's FLATTEN for semi-structured VARIANT columns
- Prefer DATE_TRUNC and DATEADD over non-Snowflake functions
- Use RESULT_SCAN for query result caching awareness
- Write CTEs for readability
- Always alias columns explicitly
- Consider clustering keys in WHERE clauses
- Use ILIKE for case-insensitive string matching
Respond ONLY with a valid JSON object matching the requested schema."""

SCHEMA_CONTEXT = """
Available Snowflake database: ANALYTICS_DB
Schemas: RAW (source), STAGING (cleaned), MARTS (final)

Key tables:
  MARTS.FCT_ORDERS       — fact table, ORDER_KEY (PK), CUSTOMER_KEY (FK), DATE_KEY (FK), GROSS_REVENUE, NET_REVENUE, IS_FIRST_ORDER
  MARTS.DIM_CUSTOMERS    — CUSTOMER_KEY (PK), CUSTOMER_SEGMENT, COUNTRY_CODE, LIFETIME_REVENUE
  MARTS.AGG_DAILY_REVENUE — REPORT_DATE, COUNTRY_CODE, CUSTOMER_SEGMENT, GROSS_REVENUE, ORDER_COUNT
  STAGING.STG_ORDERS     — ORDER_ID, CUSTOMER_ID, ORDER_DATE, STATUS, GROSS_REVENUE
  RAW.EVENTS             — EVENT_ID, SESSION_ID, EVENT_TYPE, OCCURRED_AT, PROPERTIES (VARIANT)
"""


class LLMService:
    def __init__(self):
        self.openai_key = os.getenv("OPENAI_API_KEY")
        self.anthropic_key = os.getenv("ANTHROPIC_API_KEY")
        self.use_mock = not (self.openai_key or self.anthropic_key)

        if self.openai_key:
            self.client = AsyncOpenAI(api_key=self.openai_key)
            self.provider = "openai"
        elif self.anthropic_key and HAS_ANTHROPIC:
            self.client = _anthropic.AsyncAnthropic(api_key=self.anthropic_key)
            self.provider = "anthropic"
        else:
            self.provider = "mock"

    async def _call_llm(self, system: str, user: str, max_tokens: int = 2048) -> str:
        """Unified LLM call routing to OpenAI or Anthropic."""
        if self.provider == "mock":
            return self._mock_response(user)

        if self.provider == "openai":
            resp = await self.client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                max_tokens=max_tokens,
                temperature=0.1,
            )
            return resp.choices[0].message.content

        if self.provider == "anthropic":
            resp = await self.client.messages.create(
                model="claude-opus-4-5",
                system=system,
                messages=[{"role": "user", "content": user}],
                max_tokens=max_tokens,
            )
            return resp.content[0].text

    def _mock_response(self, prompt: str) -> str:
        """Return realistic mock responses for demo mode."""
        p = prompt.lower()
        if "revenue" in p or "sales" in p:
            return json.dumps({
                "sql": (
                    "WITH daily_rev AS (\n"
                    "    SELECT\n"
                    "        r.REPORT_DATE,\n"
                    "        r.COUNTRY_CODE,\n"
                    "        r.GROSS_REVENUE,\n"
                    "        r.NET_REVENUE,\n"
                    "        r.ORDER_COUNT,\n"
                    "        LAG(r.GROSS_REVENUE) OVER (\n"
                    "            PARTITION BY r.COUNTRY_CODE\n"
                    "            ORDER BY r.REPORT_DATE\n"
                    "        ) AS prev_day_revenue\n"
                    "    FROM ANALYTICS_DB.MARTS.AGG_DAILY_REVENUE r\n"
                    "    WHERE r.REPORT_DATE >= DATEADD('day', -30, CURRENT_DATE())\n"
                    ")\n"
                    "SELECT\n"
                    "    REPORT_DATE,\n"
                    "    COUNTRY_CODE,\n"
                    "    GROSS_REVENUE,\n"
                    "    NET_REVENUE,\n"
                    "    ORDER_COUNT,\n"
                    "    ROUND(\n"
                    "        (GROSS_REVENUE - prev_day_revenue) / NULLIF(prev_day_revenue, 0) * 100, 2\n"
                    "    ) AS day_over_day_pct\n"
                    "FROM daily_rev\n"
                    "ORDER BY REPORT_DATE DESC, COUNTRY_CODE"
                ),
                "explanation": "Pulls 30-day daily revenue with day-over-day % change using LAG window function, partitioned by country.",
                "tables_used": ["ANALYTICS_DB.MARTS.AGG_DAILY_REVENUE"],
                "confidence": 0.96,
                "estimated_cost": "~0.002 credits",
            })
        elif "customer" in p or "segment" in p or "ltv" in p:
            return json.dumps({
                "sql": (
                    "SELECT\n"
                    "    c.CUSTOMER_SEGMENT,\n"
                    "    c.COUNTRY_CODE,\n"
                    "    COUNT(DISTINCT c.CUSTOMER_KEY)          AS customer_count,\n"
                    "    ROUND(AVG(c.LIFETIME_REVENUE), 2)       AS avg_ltv,\n"
                    "    ROUND(SUM(c.LIFETIME_REVENUE), 2)       AS total_revenue,\n"
                    "    ROUND(AVG(o.GROSS_REVENUE), 2)          AS avg_order_value,\n"
                    "    COUNT(o.ORDER_KEY)                       AS total_orders\n"
                    "FROM ANALYTICS_DB.MARTS.DIM_CUSTOMERS c\n"
                    "LEFT JOIN ANALYTICS_DB.MARTS.FCT_ORDERS o\n"
                    "    ON c.CUSTOMER_KEY = o.CUSTOMER_KEY\n"
                    "WHERE c.IS_ACTIVE = TRUE\n"
                    "GROUP BY 1, 2\n"
                    "ORDER BY total_revenue DESC"
                ),
                "explanation": "Aggregates customer LTV and order metrics per segment + country, joining DIM_CUSTOMERS to FCT_ORDERS on surrogate key.",
                "tables_used": ["ANALYTICS_DB.MARTS.DIM_CUSTOMERS", "ANALYTICS_DB.MARTS.FCT_ORDERS"],
                "confidence": 0.94,
                "estimated_cost": "~0.005 credits",
            })
        else:
            return json.dumps({
                "sql": (
                    "SELECT\n"
                    "    DATE_TRUNC('week', o.ORDER_DATE)         AS week_start,\n"
                    "    COUNT(DISTINCT o.ORDER_ID)               AS order_count,\n"
                    "    ROUND(SUM(o.GROSS_REVENUE), 2)           AS gross_revenue,\n"
                    "    ROUND(AVG(o.GROSS_REVENUE), 2)           AS avg_order_value\n"
                    "FROM ANALYTICS_DB.STAGING.STG_ORDERS o\n"
                    "WHERE o.ORDER_DATE >= DATEADD('month', -3, CURRENT_DATE())\n"
                    "  AND o.STATUS NOT IN ('cancelled', 'returned')\n"
                    "GROUP BY 1\n"
                    "ORDER BY 1 DESC"
                ),
                "explanation": "Weekly order summary for the past 3 months, excluding cancelled/returned orders.",
                "tables_used": ["ANALYTICS_DB.STAGING.STG_ORDERS"],
                "confidence": 0.91,
                "estimated_cost": "~0.003 credits",
            })

    async def nl_to_sql(self, question: str, schema_ctx: Optional[str] = None) -> Dict:
        schema = schema_ctx or SCHEMA_CONTEXT
        prompt = f"""Convert this question to Snowflake SQL.

Schema context:
{schema}

Question: {question}

Return a JSON object with keys:
- sql (string): the Snowflake SQL query
- explanation (string): plain English explanation of what the query does
- tables_used (array of strings): fully-qualified table names used
- confidence (float 0-1): your confidence in the translation
- estimated_cost (string): rough Snowflake credit estimate"""

        raw = await self._call_llm(SNOWFLAKE_SQL_SYSTEM, prompt)
        return self._parse_json(raw, {
            "sql": "SELECT 1",
            "explanation": "Could not parse response",
            "tables_used": [],
            "confidence": 0.0,
            "estimated_cost": "unknown",
        })

    async def optimize_sql(self, sql: str, context: Optional[str] = None) -> Dict:
        prompt = f"""Analyze and optimize this Snowflake SQL query.

SQL:
{sql}

{f'Context: {context}' if context else ''}

Return JSON with keys:
- original_sql (string)
- optimized_sql (string): improved version  
- improvements (array of strings): specific changes made
- performance_gain (string): expected improvement (e.g. "40% faster, 0.3 fewer credits")
- explanation (string): detailed rationale"""

        system = """You are a Snowflake performance expert. Focus on:
- Partition pruning with clustering keys
- Avoiding SELECT * 
- Pushing filters early in CTEs
- Using approximate functions (APPROX_COUNT_DISTINCT) where exact is unnecessary
- Materializing expensive CTEs
- Proper JOIN order (smaller tables left)
- QUALIFY instead of outer WHERE on window functions
Return ONLY valid JSON."""

        raw = await self._call_llm(system, prompt)
        return self._parse_json(raw, {
            "original_sql": sql,
            "optimized_sql": sql,
            "improvements": ["Unable to parse optimization"],
            "performance_gain": "unknown",
            "explanation": "Parse error",
        })

    async def analyze_schema(self, tables: List[str], goal: Optional[str]) -> Dict:
        prompt = f"""Analyze these Snowflake tables and their relationships.

Tables: {', '.join(tables)}
Business Goal: {goal or 'General analysis'}

Schema reference:
{SCHEMA_CONTEXT}

Return JSON with keys:
- summary (string): high-level overview of what this schema supports
- relationships (array of objects with 'from', 'to', 'join_key', 'type'): detected relationships
- recommended_joins (array of strings): specific JOIN clauses ready to use
- data_quality_notes (array of strings): potential data quality concerns
- suggested_metrics (array of strings): business metrics that could be derived"""

        raw = await self._call_llm(SNOWFLAKE_SQL_SYSTEM, prompt, max_tokens=3000)
        return self._parse_json(raw, {
            "summary": "Schema analysis unavailable",
            "relationships": [],
            "recommended_joins": [],
            "data_quality_notes": [],
            "suggested_metrics": [],
        })

    async def generate_pipeline(self, description: str, source_tables: List[str],
                                target_table: str, transformations: Optional[str]) -> Dict:
        prompt = f"""Design a complete Snowflake data pipeline.

Business Description: {description}
Source Tables: {', '.join(source_tables)}
Target Table: {target_table}
Transformation Requirements: {transformations or 'Standard cleaning and aggregation'}

Return JSON with keys:
- pipeline_name (string)
- stages (array): each with id, name, type (source/transform/sink), sql, description, depends_on
- dbt_model (string): complete dbt model SQL with Jinja templating
- schedule (string): recommended Snowflake Task CRON
- estimated_runtime (string)"""

        system = """You are a dbt + Snowflake pipeline architect.
Write production-ready dbt models with:
- {{ config(materialized='incremental') }} where appropriate  
- {{ ref() }} for table references
- Proper incremental logic with _loaded_at predicates
- Source freshness checks
Return ONLY valid JSON."""

        raw = await self._call_llm(system, prompt, max_tokens=4096)
        return self._parse_json(raw, {
            "pipeline_name": "generated_pipeline",
            "stages": [],
            "dbt_model": "-- Could not generate pipeline",
            "schedule": "0 4 * * *",
            "estimated_runtime": "unknown",
        })

    async def data_chat(self, messages: List[Dict], schema_ctx: Optional[str]) -> str:
        system = f"""You are an expert data analyst and Snowflake engineer.
Help the user understand their data, write queries, and design pipelines.
{f'Schema context: {schema_ctx}' if schema_ctx else ''}
{SCHEMA_CONTEXT}
Be concise, technical, and always suggest Snowflake-specific optimizations.
When writing SQL, use proper Snowflake syntax and best practices."""

        if self.use_mock:
            last = messages[-1]["content"].lower() if messages else ""
            if "cluster" in last:
                return "Great question! In Snowflake, clustering keys help with micro-partition pruning. For `FCT_ORDERS`, I'd recommend `CLUSTER BY (DATE_TRUNC('month', ORDER_DATE), COUNTRY_CODE)` since most queries filter on date ranges. Run `SYSTEM$CLUSTERING_INFORMATION('MARTS.FCT_ORDERS', '(DATE_TRUNC(''month'', ORDER_DATE))')` to evaluate before committing."
            if "cost" in last or "credit" in last:
                return "Snowflake costs depend on compute (credits/hr per warehouse size) + storage (~$23/TB compressed). For your workload, consider: 1) Auto-suspend warehouses after 60s idle, 2) Use `RESULT_SCAN` to avoid re-running identical queries, 3) Schedule heavy ELT in `LOADING_WH` (XL) and keep `REPORTING_WH` at S for BI tools."
            return "I can help you query, analyze, and optimize your Snowflake data warehouse. Try asking me to write a query, explain a table relationship, or optimize an existing SQL statement!"

        if self.provider == "openai":
            resp = await self.client.chat.completions.create(
                model="gpt-4o",
                messages=[{"role": "system", "content": system}] + messages,
                max_tokens=1024,
                temperature=0.3,
            )
            return resp.choices[0].message.content

        if self.provider == "anthropic":
            resp = await self.client.messages.create(
                model="claude-opus-4-5",
                system=system,
                messages=messages,
                max_tokens=1024,
            )
            return resp.content[0].text

    async def document_sql(self, sql: str) -> str:
        """Generate inline documentation for a SQL query."""
        prompt = f"""Add detailed inline comments to this Snowflake SQL.
Explain each CTE, JOIN condition, and complex expression.
Return only the commented SQL, no JSON wrapper.

SQL:
{sql}"""
        return await self._call_llm(SNOWFLAKE_SQL_SYSTEM, prompt)

    def _parse_json(self, raw: str, fallback: Dict) -> Dict:
        """Safely parse JSON from LLM response, stripping markdown fences."""
        try:
            # Strip markdown code fences
            cleaned = re.sub(r"```(?:json)?\s*", "", raw).strip().rstrip("```").strip()
            return json.loads(cleaned)
        except Exception:
            # Try to find JSON object within the text
            match = re.search(r"\{.*\}", raw, re.DOTALL)
            if match:
                try:
                    return json.loads(match.group())
                except Exception:
                    pass
            return fallback


_service: Optional[LLMService] = None


def get_llm_service() -> LLMService:
    global _service
    if _service is None:
        _service = LLMService()
    return _service
