"""Executive Dashboard — KPIs and high-level trends."""
import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROCESSED = ROOT / "data" / "processed"

st.set_page_config(page_title="Executive Dashboard", page_icon="📊", layout="wide")
st.title("📊 Executive Dashboard")

@st.cache_data
def load_features():
    return pd.read_csv(PROCESSED / "customer_features.csv")

feat = load_features()

# KPI row
c1, c2, c3, c4, c5 = st.columns(5)
total = len(feat)
churned = int(feat["churned"].sum())
churn_rate = feat["churned"].mean()
revenue = feat["customer_lifetime_value"].sum()
high_risk = int((feat["churn_probability"] > 0.6).sum()) if "churn_probability" in feat.columns else 0
avg_csat = feat["avg_customer_satisfaction"].mean()

c1.metric("Total Customers", f"{total:,}")
c2.metric("Churn Rate", f"{churn_rate*100:.1f}%", delta=f"-{churned:,} lost")
c3.metric("Lifetime Revenue", f"${revenue:,.0f}")
c4.metric("High-Risk Customers", f"{high_risk:,}", help="churn_probability > 0.6")
c5.metric("Avg CSAT", f"{avg_csat:.2f} / 5")

st.markdown("---")

col1, col2 = st.columns(2)

with col1:
    st.subheader("Churn by Plan")
    if "plan_name" in feat.columns:
        plan_churn = feat.groupby("plan_name")["churned"].mean().reset_index()
        plan_churn["churn_pct"] = plan_churn["churned"] * 100
        fig = px.bar(plan_churn, x="plan_name", y="churn_pct",
                     labels={"churn_pct": "Churn %", "plan_name": "Plan"},
                     color="churn_pct", color_continuous_scale="Reds")
        st.plotly_chart(fig, width="stretch")

with col2:
    st.subheader("Churn by Country (Top 10)")
    country_churn = (
        feat[feat["country"] != "Unknown"]
        .groupby("country")
        .agg(customers=("customer_id", "count"), churn_rate=("churned", "mean"))
        .reset_index()
        .query("customers >= 50")
        .sort_values("customers", ascending=False)
        .head(10)
    )
    country_churn["churn_pct"] = country_churn["churn_rate"] * 100
    fig = px.bar(country_churn, x="country", y="churn_pct",
                 labels={"churn_pct": "Churn %"}, color="churn_pct",
                 color_continuous_scale="OrRd")
    st.plotly_chart(fig, width="stretch")

col3, col4 = st.columns(2)
with col3:
    st.subheader("Engagement Score Distribution")
    fig = px.histogram(feat, x="engagement_score", nbins=40, color_discrete_sequence=["#E50914"])
    st.plotly_chart(fig, width="stretch")

with col4:
    st.subheader("Segment Mix")
    if "segment_name" in feat.columns:
        seg = feat["segment_name"].value_counts().reset_index()
        seg.columns = ["segment", "count"]
        fig = px.pie(seg, names="segment", values="count", hole=0.4)
        st.plotly_chart(fig, width="stretch")

st.subheader("Revenue at Risk")
if "churn_probability" in feat.columns:
    at_risk = feat[feat["churn_probability"] > 0.5]
    risk_revenue = at_risk["customer_lifetime_value"].sum()
    st.warning(f"**${risk_revenue:,.0f}** of historical LTV sits in customers with >50% churn probability ({len(at_risk):,} accounts).")
