import streamlit as st
import requests


def render(api_url: str):
    st.markdown("""
    <div class='snow-hero'>
      <h1>SnowMind</h1>
      <p>AI-powered intelligence layer for Snowflake — turn plain English into optimized SQL,
         auto-document schemas, and build LLM-augmented data pipelines in seconds.</p>
    </div>
    """, unsafe_allow_html=True)

    # ─── Status ───────────────────────────────────────────────────────────────
    col1, col2 = st.columns([3, 1])
    with col2:
        try:
            r = requests.get(f"{api_url}/health", timeout=3)
            h = r.json()
            sf_mode = h.get("snowflake", "unknown")
            llm_mode = h.get("llm_provider", "unknown")
            st.markdown(f"""
            <div style='background:#111827; border:1px solid #1E2D40; border-radius:10px; padding:1rem; font-size:0.8rem;'>
              <div style='color:#34d399; font-weight:700; margin-bottom:0.5rem;'>● API Online</div>
              <div style='color:#64748b;'>Snowflake: <span style='color:#60a5fa;'>{sf_mode}</span></div>
              <div style='color:#64748b;'>LLM: <span style='color:#a78bfa;'>{llm_mode}</span></div>
            </div>
            """, unsafe_allow_html=True)
        except Exception:
            st.markdown("""
            <div style='background:#1a0a0a; border:1px solid #3a1a1a; border-radius:10px; padding:1rem; font-size:0.8rem;'>
              <div style='color:#f87171; font-weight:700;'>● API Offline</div>
              <div style='color:#64748b;'>Start: uvicorn main:app</div>
            </div>
            """, unsafe_allow_html=True)

    # ─── Metric Cards ─────────────────────────────────────────────────────────
    with col1:
        m1, m2, m3, m4 = st.columns(4)
        metrics = [
            ("4.8M", "Orders Processed"),
            ("1.2M", "Customers"),
            ("89M", "Events Tracked"),
            ("3", "Warehouse Layers"),
        ]
        for col, (val, lbl) in zip([m1, m2, m3, m4], metrics):
            with col:
                st.markdown(f"""
                <div class='metric-card'>
                  <div class='value'>{val}</div>
                  <div class='label'>{lbl}</div>
                </div>
                """, unsafe_allow_html=True)

    st.divider()

    # ─── Feature Cards ────────────────────────────────────────────────────────
    st.markdown("### What SnowMind Can Do")
    f1, f2, f3 = st.columns(3)

    features = [
        ("💬", "Natural Language → SQL",
         "Ask questions in plain English. Get production-ready Snowflake SQL with CTEs, window functions, and proper Snowflake syntax — instantly.",
         "#00C7FF"),
        ("🔧", "LLM Pipeline Builder",
         "Describe your data transformation goal. Get a complete dbt model, Snowflake Task schedule, and staged pipeline — ready to deploy.",
         "#818CF8"),
        ("⚡", "Query Optimizer",
         "Paste slow SQL. SnowMind analyzes micro-partition usage, JOIN order, window function efficiency, and rewrites for maximum performance.",
         "#34D399"),
    ]

    for col, (icon, title, desc, color) in zip([f1, f2, f3], features):
        with col:
            st.markdown(f"""
            <div style='background:#111827; border:1px solid #1E2D40; border-radius:12px;
                        padding:1.5rem; height:180px;'>
              <div style='font-size:1.5rem;'>{icon}</div>
              <div style='font-weight:700; color:{color}; margin:0.5rem 0 0.4rem 0;
                          font-family:Syne,sans-serif;'>{title}</div>
              <div style='color:#64748B; font-size:0.82rem; line-height:1.5;'>{desc}</div>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    f4, f5, f6 = st.columns(3)

    features2 = [
        ("🔍", "Schema Intelligence",
         "Explore your Snowflake warehouse visually. Auto-detect relationships, generate JOIN suggestions, and document tables with AI.",
         "#FBBF24"),
        ("📊", "Data Lineage",
         "Interactive DAG showing your full data lineage from RAW sources through STAGING to MARTS — including dbt model dependencies.",
         "#F472B6"),
        ("🤖", "Data Chat",
         "Conversational AI assistant that understands your schema. Ask anything — query help, cost optimization, Snowflake best practices.",
         "#38BDF8"),
    ]

    for col, (icon, title, desc, color) in zip([f4, f5, f6], features2):
        with col:
            st.markdown(f"""
            <div style='background:#111827; border:1px solid #1E2D40; border-radius:12px;
                        padding:1.5rem; height:180px;'>
              <div style='font-size:1.5rem;'>{icon}</div>
              <div style='font-weight:700; color:{color}; margin:0.5rem 0 0.4rem 0;
                          font-family:Syne,sans-serif;'>{title}</div>
              <div style='color:#64748B; font-size:0.82rem; line-height:1.5;'>{desc}</div>
            </div>
            """, unsafe_allow_html=True)

    st.divider()

    # ─── Architecture ─────────────────────────────────────────────────────────
    st.markdown("### Architecture")
    st.markdown("""
    <div style='background:#111827; border:1px solid #1E2D40; border-radius:12px; padding:1.5rem;'>
      <div style='display:flex; gap:1rem; flex-wrap:wrap; align-items:center; justify-content:center;
                  font-family:DM Mono,monospace; font-size:0.82rem;'>
        <div style='background:#0D1B2A; border:1px solid #1E3A5F; border-radius:8px; padding:0.75rem 1rem; color:#60a5fa;'>
          🖥️ Streamlit UI
        </div>
        <div style='color:#374151;'>───▶</div>
        <div style='background:#1A0D2E; border:1px solid #3A1E5F; border-radius:8px; padding:0.75rem 1rem; color:#a78bfa;'>
          ⚡ FastAPI Backend
        </div>
        <div style='color:#374151;'>───▶</div>
        <div style='background:#0D2A1A; border:1px solid #1E5F3A; border-radius:8px; padding:0.75rem 1rem; color:#34d399;'>
          🧠 LLM Layer<br>
          <span style='color:#4B5563;font-size:0.72rem;'>OpenAI / Anthropic</span>
        </div>
        <div style='color:#374151;'>───▶</div>
        <div style='background:#0D1E2A; border:1px solid #1E3E5F; border-radius:8px; padding:0.75rem 1rem; color:#00C7FF;'>
          ❄️ Snowflake<br>
          <span style='color:#4B5563;font-size:0.72rem;'>Connector + SQL</span>
        </div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)
    st.markdown("""
    <div style='background:#111827; border:1px solid #1E2D40; border-radius:12px; padding:1.25rem;'>
      <div style='font-weight:700; color:#94a3b8; font-family:Syne,sans-serif; margin-bottom:0.75rem;'>
        Warehouse Architecture
      </div>
      <div style='display:flex; gap:0.5rem; flex-wrap:wrap;'>
        <span class='badge badge-raw'>RAW layer</span> ingested via Fivetran / Segment
        <span style='color:#4B5563;'>→</span>
        <span class='badge badge-stg'>STAGING</span> dbt models, deduped + typed
        <span style='color:#4B5563;'>→</span>
        <span class='badge badge-mart'>MARTS</span> fact/dim/agg tables
        <span style='color:#4B5563;'>→</span>
        <span class='badge badge-dbt'>dbt</span> incremental + SCD Type 2
      </div>
    </div>
    """, unsafe_allow_html=True)
