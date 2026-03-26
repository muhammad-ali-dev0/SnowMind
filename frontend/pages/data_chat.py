import streamlit as st
import requests


def render(api_url: str):
    st.markdown("""
    <div class='snow-hero'>
      <h1 style='font-size:1.8rem;'>🤖 Data Chat</h1>
      <p>Conversational AI that knows your Snowflake schema. Ask anything — SQL help,
         cost optimization, dbt patterns, Snowflake best practices.</p>
    </div>
    """, unsafe_allow_html=True)

    # Init chat history
    if "chat_messages" not in st.session_state:
        st.session_state.chat_messages = [
            {
                "role": "assistant",
                "content": (
                    "👋 Hi! I'm your Snowflake data assistant. I have full context of your "
                    "ANALYTICS_DB schema (RAW → STAGING → MARTS). Ask me to write queries, "
                    "explain relationships, optimize SQL, or discuss architecture decisions."
                ),
            }
        ]

    # Quick prompts
    prompts = [
        "How should I cluster the FCT_ORDERS table?",
        "Write a query for monthly cohort retention",
        "What's the most cost-efficient way to calculate APPROX_COUNT_DISTINCT?",
        "Explain the difference between RAW and STAGING layers",
    ]

    cols = st.columns(len(prompts))
    for col, prompt in zip(cols, prompts):
        with col:
            if st.button(prompt[:40] + "…" if len(prompt) > 40 else prompt,
                         use_container_width=True, key=f"p_{prompt[:15]}"):
                st.session_state.chat_messages.append({"role": "user", "content": prompt})
                st.rerun()

    st.markdown("<div style='height:1rem;'></div>", unsafe_allow_html=True)

    # Chat display
    chat_container = st.container()
    with chat_container:
        for msg in st.session_state.chat_messages:
            is_user = msg["role"] == "user"
            bg = "#1E293B" if is_user else "#111827"
            border = "#334155" if is_user else "#1E2D40"
            align = "flex-end" if is_user else "flex-start"
            color = "#e2e8f0"
            label = "You" if is_user else "🤖 SnowMind"
            label_color = "#60a5fa" if is_user else "#00C7FF"

            st.markdown(f"""
            <div style='display:flex; justify-content:{align}; margin:0.4rem 0;'>
              <div style='max-width:80%; background:{bg}; border:1px solid {border};
                          border-radius:12px; padding:0.8rem 1rem; font-size:0.85rem; line-height:1.6;'>
                <div style='font-size:0.7rem; color:{label_color}; margin-bottom:0.3rem;
                             font-family:Syne,sans-serif; font-weight:600;'>{label}</div>
                <div style='color:{color}; white-space:pre-wrap;'>{msg["content"]}</div>
              </div>
            </div>
            """, unsafe_allow_html=True)

    # Handle pending user message (from quick prompts)
    last = st.session_state.chat_messages[-1] if st.session_state.chat_messages else None
    if last and last["role"] == "user" and (
        len(st.session_state.chat_messages) < 2
        or st.session_state.chat_messages[-2]["role"] != "assistant"
        or st.session_state.chat_messages[-2]["role"] == "user"
    ):
        # Need to get reply
        pass  # handled via rerun below

    # Input
    user_input = st.chat_input("Ask about your data, schema, or SQL…")
    if user_input:
        st.session_state.chat_messages.append({"role": "user", "content": user_input})
        with st.spinner("Thinking…"):
            try:
                r = requests.post(
                    f"{api_url}/chat",
                    json={
                        "messages": [
                            {"role": m["role"], "content": m["content"]}
                            for m in st.session_state.chat_messages
                        ]
                    },
                    timeout=30,
                )
                reply = r.json().get("reply", "Sorry, I couldn't get a response.")
            except Exception as e:
                reply = f"Connection error: {e}"
        st.session_state.chat_messages.append({"role": "assistant", "content": reply})
        st.rerun()

    if st.button("🗑️ Clear Chat", use_container_width=False):
        st.session_state.chat_messages = []
        st.rerun()
