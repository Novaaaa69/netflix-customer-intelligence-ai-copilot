"""Automated Reports — generate and download executive briefs."""
import streamlit as st
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from src.llm.copilot import generate_report, root_cause_analysis

st.set_page_config(page_title="Reports", page_icon="📄", layout="wide")
st.title("📄 Automated Reports")

st.markdown(
    "Generate executive-ready briefs from the feature store and model outputs. "
    "Facts are computed; recommendations are labeled as AI interpretation."
)

period = st.radio("Report period", ["weekly", "monthly", "quarterly"], horizontal=True)

if st.button("Generate Full Report", type="primary"):
    with st.spinner("Computing metrics..."):
        report = generate_report(period)
        rca = root_cause_analysis()
    full = report + "\n\n---\n\n" + rca
    st.markdown(full)
    st.download_button(
        "Download full report (.md)",
        full,
        file_name=f"netflix_intelligence_{period}_report.md",
        mime="text/markdown",
    )

st.markdown("---")
st.subheader("Previously generated reports")
reports_dir = ROOT / "reports"
if reports_dir.exists():
    files = sorted(reports_dir.glob("*.md")) + sorted(reports_dir.glob("*.json"))
    if files:
        for f in files:
            st.write(f"📎 `{f.name}`")
    else:
        st.caption("No reports yet — generate one above.")
else:
    st.caption("Reports directory not found.")
