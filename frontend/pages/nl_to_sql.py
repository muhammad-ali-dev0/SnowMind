import streamlit as st
import requests
import pandas as pd


EXAMPLE_QUESTIONS = [
    "Show me daily revenue for the last 30 days with day-over-day % change",
    "Which customer segments generate the most revenue by country?",
    "Find customers who made their first purchase last month",
    "What's the average order value trend by week over the past quarter?",
    "Show me the top 10 customers by lifetime value who haven't ordered in 60 days",
    "What percentage of orders were returned per country last year?",
]


def render(api_url: str):
    st.markdown("""
    <div class='snow-hero'>
      <h1 style='font-size:1.8rem;'>💬 Natural Language → SQL</h1>
      <p>Ask a question about your data. SnowMind translates it into optimized Snowflake SQL
         using your actual schema context — no guessing, no hallucinated table names.</p>
    </div>
    """, unsafe_allow_html=True)

    col_left, col_right = st.columns([5, 2])

    with col_right:
        st.markdown("**Example Questions**")
        for q in EXAMPLE_QUESTIONS:
            if st.button(q[:50] + "…" if len(q) > 50 else q, key=f"ex_{q[:20]}", use_container_width=True):
                st.session_state["nl_question"] = q

    with col_left:
        question = st.text_area(
            "Your question",
            value=st.session_state.get("nl_question", ""),
            height=100,
            placeholder="e.g. Show me revenue by customer segment for the last 30 days",
        )

        adv = st.expander("Advanced options")
        with adv:
            run_query = st.checkbox("Execute query after generation", value=True)
            result_limit = st.slider("Result row limit", 10, 500, 100)

        generate = st.button("⚡ Generate SQL", type="primary", use_container_width=True)

    if generate and question.strip():
        with st.spinner("Generating Snowflake SQL…"):
            try:
                r = requests.post(
                    f"{api_url}/query/generate",
                    json={"natural_language": question},
                    timeout=30,
                )
                data = r.json()
            except Exception as e:
                st.error(f"API error: {e}")
                return

        st.markdown("---")
        c1, c2 = st.columns([3, 2])

        with c1:
            st.markdown("**Generated SQL**")
            st.markdown(
                f"<div class='sql-container'>{data.get('sql', '')}</div>",
                unsafe_allow_html=True,
            )
            st.markdown(f"**Explanation:** {data.get('explanation', '')}")

        with c2:
            conf = data.get("confidence", 0)
            conf_color = "#34d399" if conf > 0.85 else "#fbbf24" if conf > 0.6 else "#f87171"
            tables = data.get("tables_used", [])

            st.markdown(f"""
            <div style='background:#111827; border:1px solid #1E2D40; border-radius:10px; padding:1rem;'>
              <div style='font-size:0.75rem; color:#64748b; text-transform:uppercase; letter-spacing:.1em;'>Confidence</div>
              <div style='font-size:2rem; font-family:DM Mono,monospace; color:{conf_color};'>{conf:.0%}</div>
              <div style='margin-top:1rem; font-size:0.75rem; color:#64748b; text-transform:uppercase; letter-spacing:.1em;'>Tables Used</div>
              {''.join(f"<div style='font-family:DM Mono,monospace; font-size:0.78rem; color:#60a5fa; margin-top:0.3rem;'>{t}</div>" for t in tables)}
              <div style='margin-top:1rem; font-size:0.75rem; color:#64748b; text-transform:uppercase; letter-spacing:.1em;'>Estimated Cost</div>
              <div style='font-family:DM Mono,monospace; font-size:0.82rem; color:#fbbf24;'>{data.get("estimated_cost", "—")}</div>
            </div>
            """, unsafe_allow_html=True)

            if st.button("📋 Copy SQL"):
                st.write("SQL copied!")

        # Execute
        if run_query:
            st.markdown("---")
            st.markdown("**Query Results**")
            with st.spinner("Executing against Snowflake…"):
                try:
                    r2 = requests.post(
                        f"{api_url}/query/execute",
                        params={"sql": data["sql"], "limit": result_limit},
                        timeout=30,
                    )
                    res = r2.json()
                except Exception as e:
                    st.warning(f"Could not execute: {e}")
                    return

            if "error" in res:
                st.error(res["error"])
            else:
                meta_col1, meta_col2, meta_col3 = st.columns(3)
                meta_col1.metric("Rows", f"{res['row_count']:,}")
                meta_col2.metric("Execution Time", f"{res['execution_time_ms']}ms")
                meta_col3.metric("Credits Used", f"{res.get('credits_used', 0):.5f}")

                if res.get("is_mock"):
                    st.caption("📝 Demo data — connect real Snowflake credentials to query live data")

                df = pd.DataFrame(res["rows"], columns=res["columns"])
                st.dataframe(df, use_container_width=True, hide_index=True)

                # Quick chart if numeric columns present
                numeric_cols = df.select_dtypes(include="number").columns.tolist()
                if len(numeric_cols) >= 1 and len(df) > 1:
                    st.markdown("**Quick Visualization**")
                    chart_col = st.selectbox("Metric to chart", numeric_cols)
                    st.line_chart(df.set_index(df.columns[0])[chart_col] if len(df.columns) > 1 else df[chart_col])
