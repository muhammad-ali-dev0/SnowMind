import streamlit as st
import requests
import pandas as pd
from datetime import datetime


def render(api_url: str):
    st.markdown("""
    <div class='snow-hero'>
      <h1 style='font-size:1.8rem;'>📈 Warehouse Monitoring</h1>
      <p>Real-time visibility into Snowflake warehouse usage, credit consumption,
         query history, and performance trends.</p>
    </div>
    """, unsafe_allow_html=True)

    if st.button("🔄 Refresh", use_container_width=False):
        st.rerun()

    # ─── Warehouse Status ─────────────────────────────────────────────────────
    try:
        r = requests.get(f"{api_url}/warehouse/usage", timeout=5)
        warehouses = r.json().get("warehouses", [])
    except Exception:
        warehouses = []

    if warehouses:
        st.markdown("### Warehouses")
        cols = st.columns(len(warehouses))
        for col, wh in zip(cols, warehouses):
            status = wh.get("status", "UNKNOWN")
            status_color = "#34d399" if status == "STARTED" else "#64748b"
            status_dot = "●" if status == "STARTED" else "○"
            with col:
                st.markdown(f"""
                <div style='background:#111827; border:1px solid #1E2D40; border-radius:12px; padding:1.25rem;'>
                  <div style='display:flex; justify-content:space-between; align-items:center; margin-bottom:0.75rem;'>
                    <span style='font-family:Syne,sans-serif; font-weight:700; color:#e2e8f0; font-size:0.9rem;'>
                      {wh.get("warehouse_name","")}
                    </span>
                    <span style='color:{status_color}; font-size:0.75rem;'>{status_dot} {status}</span>
                  </div>
                  <div style='display:grid; grid-template-columns:1fr 1fr; gap:0.5rem;'>
                    <div>
                      <div style='font-family:DM Mono,monospace; font-size:1.1rem; color:#00C7FF;'>
                        {wh.get("credits_used_today", 0):.3f}
                      </div>
                      <div style='font-size:0.7rem; color:#64748b; text-transform:uppercase;'>credits today</div>
                    </div>
                    <div>
                      <div style='font-family:DM Mono,monospace; font-size:1.1rem; color:#818CF8;'>
                        {wh.get("queries_today", 0):,}
                      </div>
                      <div style='font-size:0.7rem; color:#64748b; text-transform:uppercase;'>queries today</div>
                    </div>
                    <div>
                      <div style='font-family:DM Mono,monospace; font-size:1.1rem; color:#34D399;'>
                        {wh.get("credits_used_week", 0):.1f}
                      </div>
                      <div style='font-size:0.7rem; color:#64748b; text-transform:uppercase;'>credits this week</div>
                    </div>
                    <div>
                      <div style='font-family:DM Mono,monospace; font-size:1.1rem; color:#FBBF24;'>
                        {wh.get("avg_query_time_ms", 0):,}ms
                      </div>
                      <div style='font-size:0.7rem; color:#64748b; text-transform:uppercase;'>avg query time</div>
                    </div>
                  </div>
                </div>
                """, unsafe_allow_html=True)

    st.markdown("### Query History")

    try:
        r2 = requests.get(f"{api_url}/query/history?limit=20", timeout=5)
        history = r2.json().get("history", [])
    except Exception:
        history = []

    if history:
        df = pd.DataFrame(history)
        df["executed_at"] = pd.to_datetime(df["executed_at"]).dt.strftime("%Y-%m-%d %H:%M")

        # Display styled table
        st.dataframe(
            df[["query_id", "sql", "execution_time_ms", "credits_used", "rows_produced", "status", "executed_at"]],
            use_container_width=True,
            hide_index=True,
            column_config={
                "query_id": st.column_config.TextColumn("Query ID", width=120),
                "sql": st.column_config.TextColumn("SQL", width=300),
                "execution_time_ms": st.column_config.NumberColumn("Time (ms)", format="%d"),
                "credits_used": st.column_config.NumberColumn("Credits", format="%.5f"),
                "rows_produced": st.column_config.NumberColumn("Rows"),
                "status": st.column_config.TextColumn("Status", width=80),
                "executed_at": st.column_config.TextColumn("Executed At", width=140),
            },
        )

        # Credit usage chart
        st.markdown("### Credit Usage Over Time")
        credit_data = pd.DataFrame({
            "query": range(len(history)),
            "credits": [h["credits_used"] for h in history],
            "time_ms": [h["execution_time_ms"] for h in history],
        })
        tab1, tab2 = st.tabs(["Credits Used", "Execution Time"])
        with tab1:
            st.bar_chart(credit_data.set_index("query")["credits"])
        with tab2:
            st.line_chart(credit_data.set_index("query")["time_ms"])
    else:
        st.info("No query history available")

    st.divider()
    st.markdown("""
    <div style='background:#111827; border:1px solid #1E2D40; border-radius:10px; padding:1.25rem;'>
      <div style='font-family:Syne,sans-serif; font-weight:700; color:#94a3b8; margin-bottom:0.75rem;'>
        💡 Cost Optimization Tips
      </div>
      <div style='display:grid; grid-template-columns:1fr 1fr; gap:0.75rem; font-size:0.82rem; color:#64748b; line-height:1.6;'>
        <div>• Auto-suspend warehouses after <span style='color:#00C7FF;'>60s idle</span> to avoid wasted credits</div>
        <div>• Use <span style='color:#a78bfa;'>RESULT_SCAN</span> to reuse cached results within 24hrs</div>
        <div>• Schedule heavy ELT in <span style='color:#34d399;'>off-peak hours</span> (CRON: 0 3 * * *)</div>
        <div>• Use <span style='color:#fbbf24;'>APPROX_COUNT_DISTINCT</span> where exact counts aren't required</div>
        <div>• Cluster keys on your most common <span style='color:#00C7FF;'>WHERE / JOIN</span> columns</div>
        <div>• Prefer <span style='color:#a78bfa;'>incremental dbt models</span> over full table refreshes</div>
      </div>
    </div>
    """, unsafe_allow_html=True)
