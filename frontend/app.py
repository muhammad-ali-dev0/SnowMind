"""
SnowMind — AI-Powered Snowflake Intelligence Platform
Streamlit Frontend
"""

import streamlit as st

st.set_page_config(
    page_title="SnowMind",
    page_icon="❄️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Custom CSS ───────────────────────────────────────────────────────────────
st.markdown("""
<style>
  @import url('https://fonts.googleapis.com/css2?family=DM+Mono:wght@400;500&family=Syne:wght@400;600;700;800&display=swap');

  :root {
    --snow-blue: #00C7FF;
    --snow-dark: #0A0E1A;
    --snow-surface: #111827;
    --snow-border: #1E2D40;
    --snow-accent: #38BDF8;
    --snow-purple: #818CF8;
    --snow-green: #34D399;
    --snow-warn: #FBBF24;
    --snow-text: #E2E8F0;
    --snow-muted: #64748B;
  }

  .stApp { background: var(--snow-dark); font-family: 'Syne', sans-serif; }
  .stSidebar { background: var(--snow-surface) !important; border-right: 1px solid var(--snow-border); }
  code, .stCode { font-family: 'DM Mono', monospace !important; }

  .snow-hero {
    background: linear-gradient(135deg, #0A0E1A 0%, #0F1E35 50%, #0A0E1A 100%);
    border: 1px solid var(--snow-border);
    border-radius: 16px;
    padding: 2.5rem;
    margin-bottom: 2rem;
    position: relative;
    overflow: hidden;
  }
  .snow-hero::before {
    content: '';
    position: absolute;
    top: -50%;
    left: -50%;
    width: 200%;
    height: 200%;
    background: radial-gradient(circle at 30% 50%, rgba(0,199,255,0.06) 0%, transparent 50%),
                radial-gradient(circle at 70% 50%, rgba(129,140,248,0.06) 0%, transparent 50%);
  }
  .snow-hero h1 {
    font-family: 'Syne', sans-serif;
    font-weight: 800;
    font-size: 2.4rem;
    background: linear-gradient(135deg, #00C7FF, #818CF8);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin: 0 0 0.5rem 0;
  }
  .snow-hero p { color: var(--snow-muted); font-size: 1rem; margin: 0; }

  .metric-card {
    background: var(--snow-surface);
    border: 1px solid var(--snow-border);
    border-radius: 12px;
    padding: 1.25rem;
    text-align: center;
  }
  .metric-card .value {
    font-family: 'DM Mono', monospace;
    font-size: 1.8rem;
    font-weight: 600;
    color: var(--snow-blue);
  }
  .metric-card .label {
    font-size: 0.75rem;
    color: var(--snow-muted);
    text-transform: uppercase;
    letter-spacing: 0.1em;
    margin-top: 0.25rem;
  }

  .badge {
    display: inline-block;
    padding: 0.2rem 0.6rem;
    border-radius: 4px;
    font-family: 'DM Mono', monospace;
    font-size: 0.7rem;
    font-weight: 500;
    margin: 0 0.2rem;
  }
  .badge-raw    { background: #1a2440; color: #60a5fa; border: 1px solid #1e3a5f; }
  .badge-stg    { background: #1a2a20; color: #34d399; border: 1px solid #1e4030; }
  .badge-mart   { background: #2a1a40; color: #a78bfa; border: 1px solid #3a2060; }
  .badge-dbt    { background: #2a2a1a; color: #fbbf24; border: 1px solid #3a3a1e; }

  .sql-container {
    background: #0D1117;
    border: 1px solid var(--snow-border);
    border-radius: 8px;
    padding: 1rem;
    font-family: 'DM Mono', monospace;
    font-size: 0.82rem;
    line-height: 1.6;
    color: #79c0ff;
    white-space: pre-wrap;
    overflow-x: auto;
  }

  .pipeline-stage {
    background: var(--snow-surface);
    border-left: 3px solid var(--snow-blue);
    border-radius: 0 8px 8px 0;
    padding: 1rem 1.25rem;
    margin: 0.5rem 0;
  }
  .pipeline-stage.transform { border-color: var(--snow-purple); }
  .pipeline-stage.sink      { border-color: var(--snow-green); }

  div[data-testid="stSidebarContent"] h2,
  div[data-testid="stSidebarContent"] h3 {
    font-family: 'Syne', sans-serif;
    color: var(--snow-text);
  }

  .stTabs [data-baseweb="tab"] {
    font-family: 'Syne', sans-serif;
    font-weight: 600;
    color: var(--snow-muted);
  }
  .stTabs [aria-selected="true"] { color: var(--snow-blue) !important; }
  .stTabs [data-baseweb="tab-highlight"] { background: var(--snow-blue) !important; }

  .stButton > button {
    font-family: 'Syne', sans-serif;
    font-weight: 600;
    border-radius: 8px;
    border: 1px solid var(--snow-border);
    background: var(--snow-surface);
    color: var(--snow-text);
    transition: all 0.2s;
  }
  .stButton > button:hover {
    border-color: var(--snow-blue);
    color: var(--snow-blue);
    background: rgba(0,199,255,0.05);
  }
  .stTextInput > div > div > input,
  .stTextArea textarea {
    background: var(--snow-surface) !important;
    border: 1px solid var(--snow-border) !important;
    color: var(--snow-text) !important;
    font-family: 'DM Mono', monospace !important;
    border-radius: 8px !important;
  }
  .stSelectbox > div > div {
    background: var(--snow-surface) !important;
    border: 1px solid var(--snow-border) !important;
    border-radius: 8px !important;
  }
</style>
""", unsafe_allow_html=True)

# ─── Sidebar ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style='padding: 0.5rem 0 1.5rem 0;'>
      <span style='font-family:Syne,sans-serif; font-weight:800; font-size:1.4rem;
                   background:linear-gradient(135deg,#00C7FF,#818CF8);
                   -webkit-background-clip:text; -webkit-text-fill-color:transparent;'>
        ❄️ SnowMind
      </span>
      <div style='color:#64748B; font-size:0.75rem; margin-top:0.25rem;'>
        AI × Snowflake Intelligence
      </div>
    </div>
    """, unsafe_allow_html=True)

    page = st.radio(
        "Navigate",
        ["🏠 Overview", "💬 NL → SQL", "🔍 Schema Explorer", "⚡ Query Optimizer",
         "🔧 Pipeline Builder", "📊 Lineage Graph", "🤖 Data Chat", "📈 Monitoring"],
        label_visibility="collapsed",
    )

    st.divider()
    st.markdown("**Connection**")
    api_url = st.text_input("API URL", value="http://localhost:8000", key="api_url")

    st.divider()
    st.markdown("""
    <div style='font-size:0.7rem; color:#64748B; line-height:1.6;'>
      <strong style='color:#94a3b8;'>Stack</strong><br>
      🐍 FastAPI + Pydantic<br>
      ❄️ Snowflake Connector<br>
      🧠 OpenAI / Anthropic<br>
      🎯 dbt models<br>
      🐳 Docker Compose
    </div>
    """, unsafe_allow_html=True)


# ─── Route to pages ───────────────────────────────────────────────────────────
import importlib, sys, os

page_map = {
    "🏠 Overview":          "pages.overview",
    "💬 NL → SQL":          "pages.nl_to_sql",
    "🔍 Schema Explorer":   "pages.schema_explorer",
    "⚡ Query Optimizer":   "pages.query_optimizer",
    "🔧 Pipeline Builder":  "pages.pipeline_builder",
    "📊 Lineage Graph":     "pages.lineage",
    "🤖 Data Chat":         "pages.data_chat",
    "📈 Monitoring":        "pages.monitoring",
}

# Add the frontend dir to path so pages can be found
sys.path.insert(0, os.path.dirname(__file__))

mod_name = page_map.get(page, "pages.overview")
try:
    mod = importlib.import_module(mod_name)
    if hasattr(mod, "render"):
        mod.render(api_url)
    else:
        importlib.reload(mod)
except ModuleNotFoundError as e:
    st.error(f"Page not found: {e}")
except Exception as e:
    st.exception(e)
