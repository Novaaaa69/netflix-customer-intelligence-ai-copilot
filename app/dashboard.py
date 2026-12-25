"""
Netflix Customer Intelligence Platform — Streamlit Entry Point
Run: streamlit run app/dashboard.py
"""
import streamlit as st
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

st.set_page_config(
    page_title="Netflix Customer Intelligence",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.title("🎬 Netflix Customer Intelligence Platform")
st.markdown("""
**End-to-end analytics · churn prediction · segmentation · CLV · AI copilot**

Use the sidebar to navigate:

| Page | Purpose |
|------|---------|
| **Executive Dashboard** | KPIs, revenue, churn overview |
| **Customer Analytics** | Demographics, engagement, plans |
| **Churn Prediction** | Score individual customers + AI explanation |
| **Customer Segmentation** | Cluster profiles and business names |
| **AI Analytics Copilot** | Text-to-SQL, RAG, reports, retention |
| **Support Intelligence** | Ticket themes, CSAT, sentiment |
| **Automated Reports** | Generate weekly / monthly briefs |
""")

st.info("Start with **Executive Dashboard** or open **AI Analytics Copilot** to ask questions in plain English.")

# Sidebar branding (inline SVG so it works offline)
with st.sidebar:
    st.markdown(
        '<div style="font-family:Arial Black,sans-serif;font-size:28px;font-weight:900;'
        'color:#E50914;letter-spacing:2px;margin-bottom:4px;">NETFLIX</div>'
        '<div style="font-size:12px;color:#888;margin-bottom:8px;">Customer Intelligence Platform</div>',
        unsafe_allow_html=True,
    )
    st.markdown("---")
    st.caption("Portfolio project · Modeled on Netflix subscription dynamics")
    st.caption("Data is fully synthetic")
