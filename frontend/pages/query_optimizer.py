import streamlit as st
import requests


EXAMPLE_SQL = """SELECT *
FROM ANALYTICS_DB.RAW.ORDERS o, ANALYTICS_DB.RAW.CUSTOMERS c
WHERE o.CUSTOMER_ID = c.CUSTOMER_ID
AND YEAR(o.ORDER_DATE) = 2024
AND o.STATUS = 'completed'
ORDER BY o.ORDER_DATE DESC"""


def render(api_url: str):
    st.markdown("""
    <div class='snow-hero'>
      <h1 style='font-size:1.8rem;'>⚡ Query Optimizer</h1>
      <p>Paste any Snowflake SQL. SnowMind analyzes micro-partition pruning, JOIN strategy,
         window function efficiency, and rewrites for maximum performance and minimum credit usage.</p>
    </div>
    """, unsafe_allow_html=True)

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("**Input SQL**")
        sql = st.text_area(
            "Paste your SQL",
            value=st.session_state.get("optimizer_sql", EXAMPLE_SQL),
            height=300,
            label_visibility="collapsed",
        )
        context = st.text_input(
            "Context (optional)",
            placeholder="e.g. This query runs every hour on REPORTING_WH XS, takes ~40s",
        )

        if st.button("⚡ Optimize", type="primary", use_container_width=True):
            with st.spinner("Analyzing and optimizing…"):
                try:
                    r = requests.post(
                        f"{api_url}/query/optimize",
                        json={"sql": sql, "context": context or None},
                        timeout=30,
                    )
                    result = r.json()
                    st.session_state["opt_result"] = result
                except Exception as e:
                    st.error(f"Optimizer error: {e}")

    with col2:
        if "opt_result" in st.session_state:
            res = st.session_state["opt_result"]
            st.markdown("**Optimized SQL**")
            st.markdown(
                f"<div class='sql-container'>{res.get('optimized_sql', '')}</div>",
                unsafe_allow_html=True,
            )

            perf = res.get("performance_gain", "")
            if perf:
                st.markdown(f"""
                <div style='background:#0D2A1A; border:1px solid #1E5F3A; border-radius:8px;
                            padding:0.75rem 1rem; margin-top:0.75rem;'>
                  <span style='color:#34d399; font-weight:700;'>🚀 {perf}</span>
                </div>
                """, unsafe_allow_html=True)

    if "opt_result" in st.session_state:
        res = st.session_state["opt_result"]
        st.divider()

        imp_col, exp_col = st.columns(2)
        with imp_col:
            st.markdown("**Improvements Made**")
            for imp in res.get("improvements", []):
                st.markdown(f"""
                <div style='background:#111827; border-left:3px solid #818CF8; border-radius:0 6px 6px 0;
                            padding:0.6rem 1rem; margin:0.4rem 0; font-size:0.85rem; color:#e2e8f0;'>
                  {imp}
                </div>
                """, unsafe_allow_html=True)

        with exp_col:
            st.markdown("**Explanation**")
            st.markdown(f"""
            <div style='background:#111827; border:1px solid #1E2D40; border-radius:10px;
                        padding:1rem; color:#94a3b8; font-size:0.85rem; line-height:1.6;'>
              {res.get('explanation', '')}
            </div>
            """, unsafe_allow_html=True)

        st.divider()

        # Side by side diff
        st.markdown("**Before / After Comparison**")
        before_col, after_col = st.columns(2)
        with before_col:
            st.markdown("<div style='color:#f87171; font-size:0.75rem; margin-bottom:0.4rem;'>ORIGINAL</div>",
                        unsafe_allow_html=True)
            st.markdown(
                f"<div class='sql-container' style='border-color:#3a1a1a;'>{res.get('original_sql', '')}</div>",
                unsafe_allow_html=True,
            )
        with after_col:
            st.markdown("<div style='color:#34d399; font-size:0.75rem; margin-bottom:0.4rem;'>OPTIMIZED</div>",
                        unsafe_allow_html=True)
            st.markdown(
                f"<div class='sql-container' style='border-color:#1E5F3A;'>{res.get('optimized_sql', '')}</div>",
                unsafe_allow_html=True,
            )

        # Document query
        st.divider()
        if st.button("📝 Generate Documentation for Optimized SQL"):
            with st.spinner("Documenting…"):
                try:
                    r = requests.post(
                        f"{api_url}/query/document",
                        params={"sql": res["optimized_sql"]},
                        timeout=30,
                    )
                    documented = r.json().get("documented_sql", "")
                    st.markdown("**Documented SQL**")
                    st.markdown(
                        f"<div class='sql-container'>{documented}</div>",
                        unsafe_allow_html=True,
                    )
                except Exception as e:
                    st.warning(f"Documentation failed: {e}")
