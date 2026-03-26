import streamlit as st
import requests


def render(api_url: str):
    st.markdown("""
    <div class='snow-hero'>
      <h1 style='font-size:1.8rem;'>🔧 LLM Pipeline Builder</h1>
      <p>Describe your data transformation goal in plain English. SnowMind generates a complete
         multi-stage pipeline with dbt models, Snowflake Task schedules, and incremental logic.</p>
    </div>
    """, unsafe_allow_html=True)

    col_form, col_output = st.columns([2, 3])

    with col_form:
        st.markdown("**Pipeline Specification**")

        description = st.text_area(
            "Describe the pipeline",
            height=100,
            placeholder="e.g. Build a customer churn risk score that combines order recency, frequency, and monetary value from orders and events data, updated daily",
        )

        source_tables_raw = st.text_area(
            "Source tables (one per line)",
            height=100,
            value="ANALYTICS_DB.MARTS.FCT_ORDERS\nANALYTICS_DB.MARTS.DIM_CUSTOMERS\nANALYTICS_DB.RAW.EVENTS",
        )

        target_table = st.text_input(
            "Target table name",
            value="ANALYTICS_DB.MARTS.CUSTOMER_CHURN_SCORES",
        )

        transformations = st.text_area(
            "Transformation requirements (optional)",
            height=80,
            placeholder="e.g. RFM scoring, normalize 0-1, handle nulls as 0, incremental on updated_at",
        )

        build = st.button("🔧 Build Pipeline", type="primary", use_container_width=True)

    with col_output:
        if build and description.strip():
            source_tables = [t.strip() for t in source_tables_raw.strip().split("\n") if t.strip()]
            with st.spinner("Generating pipeline with AI…"):
                try:
                    r = requests.post(
                        f"{api_url}/pipeline/generate",
                        json={
                            "description": description,
                            "source_tables": source_tables,
                            "target_table": target_table,
                            "transformations": transformations or None,
                        },
                        timeout=45,
                    )
                    pipeline = r.json()
                    st.session_state["pipeline"] = pipeline
                except Exception as e:
                    st.error(f"Pipeline generation failed: {e}")

        if "pipeline" in st.session_state:
            p = st.session_state["pipeline"]

            st.markdown(f"""
            <div style='background:#111827; border:1px solid #1E2D40; border-radius:10px;
                        padding:1rem; margin-bottom:1rem;'>
              <span style='font-family:Syne,sans-serif; font-weight:700; color:#00C7FF;'>
                {p.get('pipeline_name', 'Pipeline')}
              </span>
              <div style='display:flex; gap:1.5rem; margin-top:0.5rem; font-size:0.8rem;'>
                <span style='color:#64748b;'>Schedule: <span style='color:#fbbf24; font-family:DM Mono,monospace;'>
                  {p.get('schedule', '—')}</span></span>
                <span style='color:#64748b;'>Est. runtime: <span style='color:#34d399;'>
                  {p.get('estimated_runtime', '—')}</span></span>
              </div>
            </div>
            """, unsafe_allow_html=True)

            tab_stages, tab_dbt = st.tabs(["🏗️ Pipeline Stages", "📦 dbt Model"])

            with tab_stages:
                stages = p.get("stages", [])
                if stages:
                    for i, stage in enumerate(stages):
                        stage_type = stage.get("type", "transform")
                        border_color = {"source": "#00C7FF", "transform": "#818CF8", "sink": "#34D399"}.get(
                            stage_type, "#818CF8"
                        )
                        deps = stage.get("depends_on", [])
                        deps_html = " → ".join(f"<code style='color:#60a5fa;'>{d}</code>" for d in deps) if deps else "—"

                        st.markdown(f"""
                        <div style='background:#111827; border-left:3px solid {border_color};
                                    border-radius:0 8px 8px 0; padding:1rem 1.25rem; margin:0.5rem 0;'>
                          <div style='display:flex; justify-content:space-between; align-items:center;'>
                            <span style='font-family:Syne,sans-serif; font-weight:700; color:#e2e8f0;'>
                              {i+1}. {stage.get('name', '')}
                            </span>
                            <span style='background:#1a1a2e; border:1px solid {border_color}33;
                                         border-radius:4px; padding:0.15rem 0.5rem;
                                         font-size:0.7rem; color:{border_color};
                                         font-family:DM Mono,monospace;'>
                              {stage_type.upper()}
                            </span>
                          </div>
                          <div style='color:#64748b; font-size:0.82rem; margin-top:0.3rem;'>
                            {stage.get('description', '')}
                          </div>
                          <div style='color:#64748b; font-size:0.75rem; margin-top:0.4rem;'>
                            Depends on: {deps_html}
                          </div>
                          {f"<div class='sql-container' style='margin-top:0.75rem; font-size:0.75rem;'>{stage.get('sql', '')}</div>" if stage.get('sql') else ""}
                        </div>
                        """, unsafe_allow_html=True)
                else:
                    st.info("No stages generated. Try a more detailed description.")

            with tab_dbt:
                dbt_model = p.get("dbt_model", "")
                if dbt_model:
                    st.markdown("**Generated dbt Model**")
                    st.markdown(
                        f"<div class='sql-container'>{dbt_model}</div>",
                        unsafe_allow_html=True,
                    )
                    st.download_button(
                        "⬇️ Download as .sql",
                        data=dbt_model,
                        file_name=f"{p.get('pipeline_name', 'pipeline')}.sql",
                        mime="text/plain",
                    )
                else:
                    st.info("No dbt model generated.")
        else:
            st.markdown("""
            <div style='background:#111827; border:1px dashed #1E2D40; border-radius:12px;
                        padding:3rem 2rem; text-align:center; color:#374151;'>
              <div style='font-size:2rem; margin-bottom:1rem;'>🔧</div>
              <div style='color:#64748b;'>Fill in the form and click Build Pipeline<br>to generate your pipeline</div>
            </div>
            """, unsafe_allow_html=True)
