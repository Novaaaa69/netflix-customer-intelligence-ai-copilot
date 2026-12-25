"""AI Analytics Copilot — Text-to-SQL, RAG, explanations, reports, RCA, retention."""
import streamlit as st
import pandas as pd
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from src.llm.copilot import (
    text_to_sql_template, validate_sql, rag_search,
    explain_prediction, generate_report, root_cause_analysis,
    retention_recommendation, SCHEMA_DDL,
)

PROCESSED = ROOT / "data" / "processed"

st.set_page_config(page_title="AI Copilot", page_icon="🤖", layout="wide")
st.title("🤖 AI Analytics Copilot")
st.caption("Six capabilities: Text-to-SQL · RAG · Prediction Explainer · Reports · Root-Cause · Retention")

@st.cache_data
def load_feat():
    return pd.read_csv(PROCESSED / "customer_features.csv")

feat = load_feat()

tab_sql, tab_rag, tab_explain, tab_report, tab_rca, tab_retain = st.tabs([
    "Text-to-SQL", "Support RAG", "Prediction Explainer",
    "Auto Report", "Root-Cause Analysis", "Retention Advisor",
])

# ----- 1. Text-to-SQL -----
with tab_sql:
    st.subheader("Natural Language → SQL")
    st.markdown("Ask a business question. The copilot generates **SELECT-only** SQL with a hard validation layer.")
    q = st.text_input("Question", placeholder="What is the churn rate by country?")
    if st.button("Generate SQL", key="sql_btn") and q:
        sql = text_to_sql_template(q)
        ok, msg = validate_sql(sql)
        if not ok:
            st.error(f"Blocked: {msg}")
        else:
            st.code(sql, language="sql")
            st.success(f"Validation: {msg}")
            st.info(
                "In a full deployment this SQL is executed against PostgreSQL and the result "
                "is summarized by the LLM. Wire `DATABASE_URL` and an LLM API key to enable live execution."
            )
    with st.expander("Known schema"):
        st.code(SCHEMA_DDL)

# ----- 2. RAG -----
with tab_rag:
    st.subheader("RAG over Support Tickets & Feedback")
    rq = st.text_input("Search question", placeholder="What are customers saying about payment failures?")
    if st.button("Search", key="rag_btn") and rq:
        hits = rag_search(rq, top_k=6)
        if not hits:
            st.warning("No relevant documents found. Try different keywords.")
        else:
            st.markdown(f"Found **{len(hits)}** relevant records:")
            for h in hits:
                src = h["source"]
                st.markdown(f"**[{src}]** (score={h['score']}) — {h.get('category') or h.get('sentiment', '')}")
                st.write(h["text"])
                st.markdown("---")

# ----- 3. Explainer -----
with tab_explain:
    st.subheader("ML Prediction Explainer")
    cid = st.selectbox("Customer ID", sorted(feat["customer_id"].unique()), key="exp_cid")
    row = feat[feat["customer_id"] == cid].iloc[0]
    st.markdown(explain_prediction(row))
    c1, c2, c3 = st.columns(3)
    c1.metric("Churn Prob", f"{row.get('churn_probability', 0)*100:.1f}%")
    c2.metric("LTV", f"${row['customer_lifetime_value']:,.0f}")
    c3.metric("Engagement", f"{row['engagement_score']:.2f}")

# ----- 4. Report -----
with tab_report:
    st.subheader("Automated Business Report")
    period = st.selectbox("Period", ["weekly", "monthly", "quarterly"])
    if st.button("Generate Report"):
        report = generate_report(period)
        st.markdown(report)
        st.download_button("Download Markdown", report, file_name=f"report_{period}.md")

# ----- 5. RCA -----
with tab_rca:
    st.subheader("Root-Cause Analysis")
    st.markdown("Data-backed explanation of churn drivers (all numbers come from the feature store).")
    if st.button("Run Root-Cause Analysis"):
        st.markdown(root_cause_analysis())

# ----- 6. Retention -----
with tab_retain:
    st.subheader("Retention Strategy Recommendation")
    cid2 = st.selectbox("Customer ID", sorted(feat["customer_id"].unique()), key="ret_cid")
    row2 = feat[feat["customer_id"] == cid2].iloc[0]
    st.markdown(retention_recommendation(row2))
