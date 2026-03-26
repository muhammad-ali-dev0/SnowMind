"""
SnowMind API — FastAPI Backend
AI-powered Snowflake intelligence platform
"""

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import time

from models import (
    QueryRequest, QueryResponse,
    OptimizeRequest, OptimizeResponse,
    SchemaAnalysisRequest, SchemaAnalysisResponse,
    PipelineRequest, PipelineResponse,
    LineageResponse, LineageNode, LineageEdge,
    DataChatRequest, SchemaTable,
)
from snowflake_client import get_snowflake_client
from llm_service import get_llm_service


# ─── Startup / Shutdown ───────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    sf = get_snowflake_client()
    sf.connect()
    print(f"✅  Snowflake client ready (mode: {'live' if not sf.use_mock else 'mock'})")
    print(f"✅  LLM service ready (provider: {get_llm_service().provider})")
    yield
    if sf._conn:
        sf._conn.close()


# ─── App ──────────────────────────────────────────────────────────────────────

app = FastAPI(
    title="SnowMind API",
    description=(
        "AI-powered Snowflake intelligence: NL→SQL, query optimization, "
        "schema analysis, and LLM-augmented data pipeline generation."
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─── Health ───────────────────────────────────────────────────────────────────

@app.get("/health", tags=["System"])
async def health():
    sf = get_snowflake_client()
    llm = get_llm_service()
    return {
        "status": "ok",
        "snowflake": "mock" if sf.use_mock else "live",
        "llm_provider": llm.provider,
        "version": "1.0.0",
    }


# ─── Schema Endpoints ─────────────────────────────────────────────────────────

@app.get("/schema/databases", tags=["Schema"])
async def list_databases():
    sf = get_snowflake_client()
    return {"databases": sf.get_databases()}


@app.get("/schema/{database}/schemas", tags=["Schema"])
async def list_schemas(database: str):
    sf = get_snowflake_client()
    return {"schemas": sf.get_schemas(database)}


@app.get("/schema/{database}/{schema}/tables", tags=["Schema"], response_model=list[SchemaTable])
async def list_tables(database: str, schema: str):
    sf = get_snowflake_client()
    tables = sf.get_tables(database, schema)
    return tables


@app.get("/schema/{database}/{schema}/{table}/ddl", tags=["Schema"])
async def get_ddl(database: str, schema: str, table: str):
    sf = get_snowflake_client()
    ddl = sf.get_schema_ddl(database, schema, table)
    return {"ddl": ddl}


@app.post("/schema/analyze", tags=["Schema"], response_model=SchemaAnalysisResponse)
async def analyze_schema(req: SchemaAnalysisRequest):
    llm = get_llm_service()
    result = await llm.analyze_schema(req.tables, req.goal)
    return SchemaAnalysisResponse(**result)


# ─── Query Endpoints ──────────────────────────────────────────────────────────

@app.post("/query/generate", tags=["Query"], response_model=QueryResponse)
async def generate_query(req: QueryRequest):
    """Convert a natural language question to Snowflake SQL."""
    llm = get_llm_service()
    t0 = time.time()
    result = await llm.nl_to_sql(req.natural_language, req.schema_context)
    result["execution_time_ms"] = int((time.time() - t0) * 1000)
    return QueryResponse(**result)


@app.post("/query/execute", tags=["Query"])
async def execute_query(
    sql: str = Query(..., description="SQL query to execute"),
    limit: int = Query(500, ge=1, le=5000),
):
    """Execute SQL against Snowflake and return results."""
    sf = get_snowflake_client()
    result = sf.execute_query(sql, limit=limit)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@app.post("/query/optimize", tags=["Query"], response_model=OptimizeResponse)
async def optimize_query(req: OptimizeRequest):
    """Use LLM to analyze and optimize a Snowflake SQL query."""
    llm = get_llm_service()
    result = await llm.optimize_sql(req.sql, req.context)
    return OptimizeResponse(**result)


@app.post("/query/document", tags=["Query"])
async def document_query(sql: str = Query(...)):
    """Add AI-generated inline documentation to SQL."""
    llm = get_llm_service()
    documented = await llm.document_sql(sql)
    return {"documented_sql": documented}


@app.get("/query/history", tags=["Query"])
async def query_history(limit: int = Query(20, ge=1, le=100)):
    sf = get_snowflake_client()
    return {"history": sf.get_query_history(limit)}


# ─── Pipeline Endpoints ───────────────────────────────────────────────────────

@app.post("/pipeline/generate", tags=["Pipeline"], response_model=PipelineResponse)
async def generate_pipeline(req: PipelineRequest):
    """Generate a complete dbt + Snowflake pipeline from a description."""
    llm = get_llm_service()
    result = await llm.generate_pipeline(
        req.description,
        req.source_tables,
        req.target_table,
        req.transformations,
    )
    return PipelineResponse(**result)


@app.get("/pipeline/lineage", tags=["Pipeline"], response_model=LineageResponse)
async def get_lineage():
    """Return the full data lineage graph for the warehouse."""
    nodes = [
        LineageNode(id="raw_orders", label="RAW.ORDERS", type="source", database="ANALYTICS_DB", schema="RAW"),
        LineageNode(id="raw_customers", label="RAW.CUSTOMERS", type="source", database="ANALYTICS_DB", schema="RAW"),
        LineageNode(id="raw_events", label="RAW.EVENTS", type="source", database="ANALYTICS_DB", schema="RAW"),
        LineageNode(id="stg_orders", label="STG_ORDERS", type="model", database="ANALYTICS_DB", schema="STAGING"),
        LineageNode(id="stg_customers", label="STG_CUSTOMERS", type="model", database="ANALYTICS_DB", schema="STAGING"),
        LineageNode(id="fct_orders", label="FCT_ORDERS", type="model", database="ANALYTICS_DB", schema="MARTS"),
        LineageNode(id="dim_customers", label="DIM_CUSTOMERS", type="model", database="ANALYTICS_DB", schema="MARTS"),
        LineageNode(id="agg_daily", label="AGG_DAILY_REVENUE", type="model", database="ANALYTICS_DB", schema="MARTS"),
    ]
    edges = [
        LineageEdge(source="raw_orders", target="stg_orders", transformation="dedupe + type cast + null handling"),
        LineageEdge(source="raw_customers", target="stg_customers", transformation="PII hashing + normalization"),
        LineageEdge(source="stg_orders", target="fct_orders", transformation="surrogate key generation + incremental load"),
        LineageEdge(source="stg_customers", target="dim_customers", transformation="SCD Type 2 + LTV calculation"),
        LineageEdge(source="fct_orders", target="agg_daily", transformation="GROUP BY date + segment + country"),
        LineageEdge(source="dim_customers", target="agg_daily", transformation="JOIN on CUSTOMER_KEY"),
    ]
    return LineageResponse(nodes=nodes, edges=edges)


# ─── Warehouse Monitoring ─────────────────────────────────────────────────────

@app.get("/warehouse/usage", tags=["Monitoring"])
async def warehouse_usage():
    sf = get_snowflake_client()
    return {"warehouses": sf.get_warehouse_usage()}


# ─── Data Chat ────────────────────────────────────────────────────────────────

@app.post("/chat", tags=["Chat"])
async def data_chat(req: DataChatRequest):
    """Conversational AI for data questions and SQL help."""
    llm = get_llm_service()
    messages = [{"role": m.role, "content": m.content} for m in req.messages]
    reply = await llm.data_chat(messages, req.schema_context)
    return {"reply": reply, "provider": llm.provider}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
