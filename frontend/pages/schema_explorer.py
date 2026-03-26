import streamlit as st
import requests


def render(api_url: str):
    st.markdown("""
    <div class='snow-hero'>
      <h1 style='font-size:1.8rem;'>🔍 Schema Explorer</h1>
      <p>Browse your Snowflake warehouse — databases, schemas, tables, and columns —
         with AI-generated relationship analysis and JOIN suggestions.</p>
    </div>
    """, unsafe_allow_html=True)

    # ─── Sidebar controls ─────────────────────────────────────────────────────
    col_nav, col_main = st.columns([1, 3])

    with col_nav:
        try:
            r = requests.get(f"{api_url}/schema/databases", timeout=5)
            databases = r.json().get("databases", [])
        except Exception:
            databases = ["ANALYTICS_DB"]

        db = st.selectbox("Database", databases)

        try:
            r2 = requests.get(f"{api_url}/schema/{db}/schemas", timeout=5)
            schemas = r2.json().get("schemas", [])
        except Exception:
            schemas = ["RAW", "STAGING", "MARTS"]

        schema = st.selectbox("Schema", schemas)

        # Fetch tables
        try:
            r3 = requests.get(f"{api_url}/schema/{db}/{schema}/tables", timeout=5)
            tables = r3.json()
        except Exception:
            tables = []

        if tables:
            table_names = [t["name"] for t in tables]
            selected_table = st.radio("Tables", table_names)
        else:
            selected_table = None
            st.info("No tables found")

    with col_main:
        if not selected_table:
            st.info("Select a table to explore")
            return

        # Find table data
        table_data = next((t for t in tables if t["name"] == selected_table), None)
        if not table_data:
            return

        # Table header
        layer_badge = {
            "RAW": "badge-raw",
            "STAGING": "badge-stg",
            "MARTS": "badge-mart",
        }.get(schema.upper(), "badge-raw")

        tags_html = "".join(
            f"<span class='badge {layer_badge}'>{tag}</span>"
            for tag in table_data.get("tags", [])
        )

        row_count = table_data.get("row_count", 0)
        row_display = f"{row_count:,}" if row_count else "—"

        st.markdown(f"""
        <div style='background:#111827; border:1px solid #1E2D40; border-radius:12px;
                    padding:1.25rem; margin-bottom:1rem;'>
          <div style='display:flex; justify-content:space-between; align-items:flex-start;'>
            <div>
              <span style='font-family:DM Mono,monospace; font-size:1.1rem; color:#00C7FF; font-weight:600;'>
                {db}.{schema}.{selected_table}
              </span>
              <div style='color:#64748b; font-size:0.82rem; margin-top:0.4rem;'>
                {table_data.get("description", "")}
              </div>
              <div style='margin-top:0.5rem;'>{tags_html}</div>
            </div>
            <div style='text-align:right; font-family:DM Mono,monospace;'>
              <div style='font-size:1.5rem; color:#00C7FF;'>{row_display}</div>
              <div style='font-size:0.7rem; color:#64748b; text-transform:uppercase;'>rows</div>
            </div>
          </div>
        </div>
        """, unsafe_allow_html=True)

        tab_cols, tab_ddl, tab_ai = st.tabs(["📋 Columns", "📄 DDL", "🧠 AI Analysis"])

        with tab_cols:
            cols = table_data.get("columns", [])
            # Build a styled table
            rows_html = ""
            for c in cols:
                pk = "🔑 " if c.get("primary_key") else ""
                nullable = "✓" if c.get("nullable", True) else "✗"
                null_color = "#64748b" if nullable == "✓" else "#f87171"
                rows_html += f"""
                <tr>
                  <td style='padding:0.5rem 1rem; font-family:DM Mono,monospace; color:#60a5fa;'>{pk}{c['name']}</td>
                  <td style='padding:0.5rem 1rem; color:#a78bfa; font-family:DM Mono,monospace;'>{c['type']}</td>
                  <td style='padding:0.5rem 1rem; color:{null_color}; text-align:center;'>{nullable}</td>
                </tr>
                """

            st.markdown(f"""
            <table style='width:100%; border-collapse:collapse; background:#0D1117;
                          border:1px solid #1E2D40; border-radius:8px; overflow:hidden;'>
              <thead>
                <tr style='background:#111827; border-bottom:1px solid #1E2D40;'>
                  <th style='padding:0.6rem 1rem; text-align:left; color:#94a3b8;
                             font-family:Syne,sans-serif; font-size:0.75rem; text-transform:uppercase;'>Column</th>
                  <th style='padding:0.6rem 1rem; text-align:left; color:#94a3b8;
                             font-family:Syne,sans-serif; font-size:0.75rem; text-transform:uppercase;'>Type</th>
                  <th style='padding:0.6rem 1rem; text-align:center; color:#94a3b8;
                             font-family:Syne,sans-serif; font-size:0.75rem; text-transform:uppercase;'>Nullable</th>
                </tr>
              </thead>
              <tbody>{rows_html}</tbody>
            </table>
            """, unsafe_allow_html=True)

        with tab_ddl:
            try:
                r = requests.get(f"{api_url}/schema/{db}/{schema}/{selected_table}/ddl", timeout=5)
                ddl = r.json().get("ddl", "")
                st.markdown(f"<div class='sql-container'>{ddl}</div>", unsafe_allow_html=True)
            except Exception as e:
                st.error(f"Could not fetch DDL: {e}")

        with tab_ai:
            st.markdown("**AI Schema Analysis**")
            st.markdown("Select additional tables to analyze relationships:")
            other_tables = [f"{schema}.{t['name']}" for t in tables if t["name"] != selected_table]
            selected_others = st.multiselect("Include tables", other_tables)

            goal = st.text_input("Business goal (optional)", placeholder="e.g. Build a customer churn model")

            if st.button("🧠 Analyze with AI", type="primary"):
                all_tables = [f"{schema}.{selected_table}"] + selected_others
                with st.spinner("Analyzing schema relationships…"):
                    try:
                        r = requests.post(
                            f"{api_url}/schema/analyze",
                            json={"tables": all_tables, "goal": goal or None},
                            timeout=30,
                        )
                        analysis = r.json()
                    except Exception as e:
                        st.error(f"Analysis failed: {e}")
                        return

                st.markdown(f"""
                <div style='background:#111827; border:1px solid #1E2D40; border-radius:10px;
                            padding:1.25rem; margin-bottom:1rem;'>
                  <div style='color:#94a3b8; font-size:0.75rem; text-transform:uppercase; margin-bottom:0.5rem;'>Summary</div>
                  <div style='color:#e2e8f0; line-height:1.6;'>{analysis.get('summary', '')}</div>
                </div>
                """, unsafe_allow_html=True)

                c1, c2 = st.columns(2)
                with c1:
                    st.markdown("**Recommended JOINs**")
                    for j in analysis.get("recommended_joins", []):
                        st.markdown(f"<div class='sql-container' style='font-size:0.75rem;'>{j}</div>",
                                    unsafe_allow_html=True)

                with c2:
                    st.markdown("**Suggested Metrics**")
                    for m in analysis.get("suggested_metrics", []):
                        st.markdown(f"- {m}")

                    st.markdown("**Data Quality Notes**")
                    for n in analysis.get("data_quality_notes", []):
                        st.warning(n)
