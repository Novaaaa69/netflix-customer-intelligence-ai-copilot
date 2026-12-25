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
    st.error("Run the training pipeline first to generate segments.")
    st.stop()

# Overview
seg_summary = feat.groupby("segment_name").agg(
    customers=("customer_id", "count"),
    avg_engagement=("engagement_score", "mean"),
    avg_ltv=("customer_lifetime_value", "mean"),
    churn_rate=("churned", "mean"),
    avg_tenure=("customer_tenure_days", "mean"),
    avg_csat=("avg_customer_satisfaction", "mean"),
).reset_index()
seg_summary["churn_rate"] = (seg_summary["churn_rate"] * 100).round(1)
seg_summary["avg_ltv"] = seg_summary["avg_ltv"].round(0)
seg_summary["avg_engagement"] = seg_summary["avg_engagement"].round(3)
seg_summary["avg_tenure"] = seg_summary["avg_tenure"].round(0)
seg_summary["avg_csat"] = seg_summary["avg_csat"].round(2)

st.subheader("Segment Profiles")
st.dataframe(seg_summary, width="stretch")

c1, c2 = st.columns(2)
with c1:
    fig = px.bar(seg_summary, x="segment_name", y="customers", color="churn_rate",
                 color_continuous_scale="Reds", labels={"segment_name": "Segment", "customers": "Count"})
    st.plotly_chart(fig, width="stretch")
with c2:
    fig = px.scatter(seg_summary, x="avg_engagement", y="avg_ltv", size="customers",
                     color="churn_rate", hover_name="segment_name",
                     color_continuous_scale="RdYlGn_r",
                     labels={"avg_engagement": "Avg Engagement", "avg_ltv": "Avg LTV ($)"})
    st.plotly_chart(fig, width="stretch")

st.subheader("Business Framing")
st.markdown("""
| Segment archetype | Typical action |
|-------------------|----------------|
| **High-Value Loyal** | Protect with loyalty perks; upsell premium content |
| **At-Risk Low-Engagement** | Immediate save offer; personalized content push |
| **Price-Sensitive New Signups** | Onboarding nurture; highlight value vs cost |
| **Engaged Growers / Steady Average** | Standard lifecycle campaigns; monitor for decay |
""")

# 2D projection sample
st.subheader("Segment Map (sample)")
sample = feat.sample(min(3000, len(feat)), random_state=42)
fig = px.scatter(sample, x="engagement_score", y="customer_lifetime_value",
                 color="segment_name", opacity=0.5,
                 labels={"engagement_score": "Engagement", "customer_lifetime_value": "LTV ($)"})
st.plotly_chart(fig, width="stretch")
