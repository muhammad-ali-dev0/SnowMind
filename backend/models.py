from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from enum import Enum


class QueryRequest(BaseModel):
    natural_language: str = Field(..., description="Natural language question to convert to SQL")
    schema_context: Optional[str] = Field(None, description="Schema context for query generation")
    database: Optional[str] = "ANALYTICS_DB"
    warehouse: Optional[str] = "COMPUTE_WH"


class QueryResponse(BaseModel):
    sql: str
    explanation: str
    estimated_cost: Optional[str] = None
    tables_used: List[str] = []
    confidence: float = 0.0


class OptimizeRequest(BaseModel):
    sql: str
    context: Optional[str] = None


class OptimizeResponse(BaseModel):
    original_sql: str
    optimized_sql: str
    improvements: List[str]
    performance_gain: str
    explanation: str


class SchemaTable(BaseModel):
    name: str
    database: str
    schema: str
    columns: List[Dict[str, Any]]
    row_count: Optional[int] = None
    description: Optional[str] = None
    tags: List[str] = []


class SchemaAnalysisRequest(BaseModel):
    tables: List[str]
    goal: Optional[str] = None


class SchemaAnalysisResponse(BaseModel):
    summary: str
    relationships: List[Dict[str, str]]
    recommended_joins: List[str]
    data_quality_notes: List[str]
    suggested_metrics: List[str]


class PipelineStage(BaseModel):
    id: str
    name: str
    type: str  # source, transform, sink
    sql: Optional[str] = None
    description: str
    depends_on: List[str] = []


class PipelineRequest(BaseModel):
    description: str
    source_tables: List[str]
    target_table: str
    transformations: Optional[str] = None


class PipelineResponse(BaseModel):
    pipeline_name: str
    stages: List[PipelineStage]
    dbt_model: str
    schedule: str
    estimated_runtime: str


class LineageNode(BaseModel):
    id: str
    label: str
    type: str  # table, view, model, source
    database: str
    schema: str


class LineageEdge(BaseModel):
    source: str
    target: str
    transformation: str


class LineageResponse(BaseModel):
    nodes: List[LineageNode]
    edges: List[LineageEdge]


class ChatMessage(BaseModel):
    role: str
    content: str


class DataChatRequest(BaseModel):
    messages: List[ChatMessage]
    schema_context: Optional[str] = None
    active_database: Optional[str] = "ANALYTICS_DB"
