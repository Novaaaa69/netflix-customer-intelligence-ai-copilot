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

Use the sidebar to navigate the seven pages.
""")
st.info("Start with **Executive Dashboard** or open **AI Analytics Copilot** to ask questions in plain English.")

with st.sidebar:
    st.caption("Portfolio project · Modeled on Netflix subscription dynamics")
    st.caption("Data is fully synthetic")
