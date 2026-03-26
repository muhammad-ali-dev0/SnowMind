# ❄️ SnowMind — AI-Powered Snowflake Intelligence Platform

> **Turn plain English into optimized Snowflake SQL. Auto-generate dbt pipelines. Chat with your data warehouse.**

[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?style=flat-square&logo=fastapi)](https://fastapi.tiangolo.com)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.40-FF4B4B?style=flat-square&logo=streamlit)](https://streamlit.io)
[![Snowflake](https://img.shields.io/badge/Snowflake-Ready-29B5E8?style=flat-square&logo=snowflake)](https://snowflake.com)
[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python)](https://python.org)
[![OpenAI](https://img.shields.io/badge/LLM-OpenAI%20%7C%20Anthropic-412991?style=flat-square)](https://openai.com)

---

## What It Does

SnowMind is a **full-stack AI data engineering platform** that combines deep Snowflake expertise with LLM capabilities. It's built to demonstrate real-world skills in:

- **Advanced Snowflake SQL** — window functions, QUALIFY, FLATTEN, MERGE, clustering, data masking, Python UDFs
- **LLM-augmented data pipelines** — natural language → production SQL, AI-generated dbt models
- **Modern data architecture** — RAW → STAGING → MARTS medallion architecture with full lineage tracking
- **Production-grade APIs** — FastAPI backend with Pydantic validation, async LLM calls, Snowflake connector

---

## Features

| Feature                 | Description                                                                                     |
| ----------------------- | ----------------------------------------------------------------------------------------------- |
| **💬 NL → SQL**         | Ask questions in plain English, get optimized Snowflake SQL with CTEs and window functions      |
| **⚡ Query Optimizer**  | Paste slow SQL → AI rewrites with micro-partition pruning, JOIN order fixes, QUALIFY usage      |
| **🔍 Schema Explorer**  | Browse databases/schemas/tables, view DDL, get AI-generated JOIN suggestions                    |
| **🔧 Pipeline Builder** | Describe a transformation → get a complete dbt model + Snowflake Task schedule                  |
| **📊 Lineage Graph**    | Interactive DAG from RAW sources through STAGING to MARTS with transformation details           |
| **🤖 Data Chat**        | Conversational assistant with full schema context — SQL help, cost optimization, best practices |
| **📈 Monitoring**       | Warehouse credit usage, query history, performance trends                                       |

---

## Tech Stack

```
Frontend:   Streamlit (multi-page, custom CSS, dark theme)
Backend:    FastAPI + Pydantic v2 (async, fully typed)
Database:   Snowflake (connector + SQL, fallback to rich mock data)
LLM:        OpenAI GPT-4o or Anthropic Claude (configurable)
Pipelines:  dbt models (incremental, SCD Type 2, surrogate keys)
Infra:      Docker Compose (two-service: api + frontend)
```

---

## Quick Start

### 1. Clone & configure

```bash
git clone https://github.com/YOUR_USERNAME/snowmind.git
cd snowmind
cp .env.example .env
# Edit .env — all credentials are optional, app runs in demo mode without them
```

### 2a. Run with Docker Compose

```bash
docker-compose up --build
# API:      http://localhost:8000/docs
# Frontend: http://localhost:8501
```

### 2b. Run locally

```bash
pip install -r requirements.txt

# Terminal 1 — API
cd backend
uvicorn main:app --reload --port 8000

# Terminal 2 — Frontend
cd frontend
streamlit run app.py
```

---

## Architecture

```
┌─────────────────────┐     HTTP/REST      ┌──────────────────────┐
│   Streamlit UI      │ ─────────────────▶ │   FastAPI Backend    │
│   (8 pages)         │                    │   /query/generate    │
│   Dark theme        │                    │   /query/optimize    │
│   Custom CSS        │                    │   /schema/analyze    │
└─────────────────────┘                    │   /pipeline/generate │
                                           │   /pipeline/lineage  │
                                           │   /chat              │
                                           └──────────┬───────────┘
                                                      │
                              ┌───────────────────────┼────────────────────────┐
                              ▼                        ▼                        ▼
                   ┌──────────────────┐   ┌──────────────────┐   ┌────────────────────┐
                   │  Snowflake       │   │  LLM Layer       │   │  Mock Layer        │
                   │  Connector       │   │  OpenAI GPT-4o   │   │  (demo mode,       │
                   │  (live queries)  │   │  or Anthropic    │   │   no keys needed)  │
                   └──────────────────┘   └──────────────────┘   └────────────────────┘
```

### Data Warehouse Layers

```
RAW (source)          STAGING (cleaned)        MARTS (business)
────────────          ─────────────────        ────────────────
orders         ──▶    stg_orders        ──▶    fct_orders
customers      ──▶    stg_customers     ──▶    dim_customers
events                                  ──▶    agg_daily_revenue
```

---

## Snowflake Patterns Demonstrated

This project includes production-ready examples of:

### SQL Expertise

- **Window functions**: `RANK`, `PERCENT_RANK`, `LAG/LEAD`, `ROWS UNBOUNDED PRECEDING`
- **QUALIFY clause** — Snowflake-native alternative to outer subquery filtering on window results
- **FLATTEN + LATERAL** — parsing nested `VARIANT` / semi-structured JSON columns
- **GENERATOR table function** — zero-filling date spine gaps in time series
- **RESULT_SCAN** — reusing cached query results without recomputation
- **MERGE statement** — incremental upsert pattern for production pipelines

### Snowflake Features

- **Dynamic Data Masking** — PII protection policies per role
- **Clustering keys** + `SYSTEM$CLUSTERING_INFORMATION` analysis
- **Python UDFs** via Snowpark — ML model scoring inside Snowflake
- **Incremental MERGE** with late-arrival handling (3-day lookback window)

### dbt Patterns

- Incremental models with `unique_key` + `merge` strategy
- SCD Type 2 for customer dimension history
- Surrogate key generation with `dbt_utils.generate_surrogate_key`
- `is_incremental()` guard for efficient partial refreshes
- Proper `{{ source() }}` and `{{ ref() }}` usage

---

## API Reference

Full interactive docs at `http://localhost:8000/docs`

| Method | Endpoint                       | Description                            |
| ------ | ------------------------------ | -------------------------------------- |
| `POST` | `/query/generate`              | Natural language → Snowflake SQL       |
| `POST` | `/query/execute`               | Run SQL, return results                |
| `POST` | `/query/optimize`              | AI query optimization                  |
| `POST` | `/query/document`              | Auto-document SQL with inline comments |
| `GET`  | `/query/history`               | Recent query history                   |
| `GET`  | `/schema/{db}/{schema}/tables` | List tables with metadata              |
| `POST` | `/schema/analyze`              | AI relationship + JOIN analysis        |
| `POST` | `/pipeline/generate`           | dbt model + pipeline generation        |
| `GET`  | `/pipeline/lineage`            | Full warehouse lineage graph           |
| `GET`  | `/warehouse/usage`             | Credit usage + warehouse status        |
| `POST` | `/chat`                        | Conversational data assistant          |

---

## Demo Mode

**No credentials needed.** The app ships with a rich mock layer that generates:

- Realistic Snowflake query results (orders, customers, revenue data)
- Plausible query history with credit usage and execution times
- Full schema metadata for an e-commerce analytics warehouse
- Intelligent LLM responses (using built-in response templates)

Set `OPENAI_API_KEY` or `ANTHROPIC_API_KEY` to enable real AI generation.
Set Snowflake env vars to connect to a real warehouse.

---

## Project Structure

```
snowmind/
├── backend/
│   ├── main.py               # FastAPI app, all routes
│   ├── models.py             # Pydantic request/response models
│   ├── snowflake_client.py   # Snowflake connector + mock layer
│   └── llm_service.py        # OpenAI / Anthropic / mock LLM
├── frontend/
│   ├── app.py                # Streamlit entry point + routing
│   └── pages/
│       ├── overview.py       # Landing page + architecture
│       ├── nl_to_sql.py      # Natural language → SQL
│       ├── schema_explorer.py
│       ├── query_optimizer.py
│       ├── pipeline_builder.py
│       ├── lineage.py        # Interactive DAG (D3.js in HTML component)
│       ├── data_chat.py      # Chat interface
│       └── monitoring.py     # Warehouse metrics
├── pipelines/
│   ├── dbt_project.yml
│   └── sample_data/
│       ├── stg_orders.sql              # Staging model with dedup + QUALIFY
│       ├── fct_orders.sql              # Incremental fact table + surrogate keys
│       └── advanced_snowflake_patterns.sql  # Pattern library
├── docker-compose.yml
├── Dockerfile.api
├── Dockerfile.frontend
├── requirements.txt
└── .env.example
```
