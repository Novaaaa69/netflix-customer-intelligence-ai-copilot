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

@st.cache_data
def load_feat():
    return pd.read_csv(PROCESSED / "customer_features.csv")

feat = load_feat()
tab_sql, tab_rag, tab_explain, tab_report, tab_rca, tab_retain = st.tabs([
    "Text-to-SQL", "Support RAG", "Prediction Explainer",
    "Auto Report", "Root-Cause Analysis", "Retention Advisor",
])
with tab_sql:
    q = st.text_input("Question", placeholder="What is the churn rate by country?")
    if st.button("Generate SQL") and q:
        sql = text_to_sql_template(q)
        ok, msg = validate_sql(sql)
        if ok:
            st.code(sql, language="sql")
            st.success(msg)
        else:
            st.error(msg)
with tab_rag:
    rq = st.text_input("Search", placeholder="payment failures")
    if st.button("Search") and rq:
        for h in rag_search(rq):
            st.write(h)
with tab_report:
    if st.button("Generate monthly report"):
        st.markdown(generate_report("monthly"))
with tab_rca:
    if st.button("Run RCA"):
        st.markdown(root_cause_analysis())
with tab_explain:
    cid = st.selectbox("Customer", sorted(feat["customer_id"].unique()))
    st.markdown(explain_prediction(feat[feat["customer_id"]==cid].iloc[0]))
with tab_retain:
    cid2 = st.selectbox("Customer ID", sorted(feat["customer_id"].unique()), key="ret")
    st.markdown(retention_recommendation(feat[feat["customer_id"]==cid2].iloc[0]))
