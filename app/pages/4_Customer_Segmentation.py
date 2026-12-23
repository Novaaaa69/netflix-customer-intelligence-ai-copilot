"""Customer Segmentation — cluster profiles."""
import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROCESSED = ROOT / "data" / "processed"

st.set_page_config(page_title="Segmentation", page_icon="🧩", layout="wide")
st.title("🧩 Customer Segmentation")

@st.cache_data
def load():
    return pd.read_csv(PROCESSED / "customer_features.csv")

feat = load()
if "segment_name" not in feat.columns:
    st.error("Run scripts/retrain_models.py first to generate segments.")
    st.stop()

seg_summary = feat.groupby("segment_name").agg(
    customers=("customer_id", "count"),
    avg_engagement=("engagement_score", "mean"),
    avg_ltv=("customer_lifetime_value", "mean"),
    churn_rate=("churned", "mean"),
).reset_index()
seg_summary["churn_rate"] = (seg_summary["churn_rate"] * 100).round(1)
st.dataframe(seg_summary, use_container_width=True)
fig = px.bar(seg_summary, x="segment_name", y="customers", color="churn_rate", color_continuous_scale="Reds")
st.plotly_chart(fig, use_container_width=True)
