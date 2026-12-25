"""Customer Analytics — demographics, engagement, subscriptions."""
import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROCESSED = ROOT / "data" / "processed"

st.set_page_config(page_title="Customer Analytics", page_icon="👥", layout="wide")
st.title("👥 Customer Analytics")

@st.cache_data
def load():
    return pd.read_csv(PROCESSED / "customer_features.csv")

feat = load()

tab1, tab2, tab3 = st.tabs(["Demographics", "Engagement", "Subscriptions & Value"])

with tab1:
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Age Distribution")
        fig = px.histogram(feat, x="age", nbins=30, color_discrete_sequence=["#E50914"])
        st.plotly_chart(fig, width="stretch")
    with c2:
        st.subheader("Acquisition Channel")
        acq = feat["acquisition_channel"].value_counts().reset_index()
        acq.columns = ["channel", "count"]
        fig = px.bar(acq, x="channel", y="count", color="count", color_continuous_scale="Reds")
        st.plotly_chart(fig, width="stretch")

    st.subheader("Customers by Country")
    country = feat[feat["country"] != "Unknown"]["country"].value_counts().head(15).reset_index()
    country.columns = ["country", "count"]
    fig = px.bar(country, x="country", y="count", color="count", color_continuous_scale="Blues")
    st.plotly_chart(fig, width="stretch")

with tab2:
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Engagement vs Churn")
        fig = px.box(feat, x="churned", y="engagement_score",
                     labels={"churned": "Churned (0/1)", "engagement_score": "Engagement Score"},
                     color="churned", color_discrete_sequence=["#44bb66", "#E50914"])
        st.plotly_chart(fig, width="stretch")
    with c2:
        st.subheader("Days Since Last Activity")
        fig = px.histogram(feat, x="days_since_last_activity", nbins=40,
                           color_discrete_sequence=["#564d4d"])
        st.plotly_chart(fig, width="stretch")

    st.subheader("Watch Minutes vs Lifetime Value")
    sample = feat.sample(min(2000, len(feat)), random_state=42)
    fig = px.scatter(sample, x="total_watch_minutes", y="customer_lifetime_value",
                     color="churned", color_discrete_sequence=["#44bb66", "#E50914"],
                     opacity=0.5, labels={"total_watch_minutes": "Total Watch Minutes",
                                          "customer_lifetime_value": "LTV ($)"})
    st.plotly_chart(fig, width="stretch")

with tab3:
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Plan Mix")
        if "plan_name" in feat.columns:
            plan = feat["plan_name"].value_counts().reset_index()
            plan.columns = ["plan", "count"]
            fig = px.pie(plan, names="plan", values="count", hole=0.35)
            st.plotly_chart(fig, width="stretch")
    with c2:
        st.subheader("LTV Distribution")
        fig = px.histogram(feat, x="customer_lifetime_value", nbins=40,
                           color_discrete_sequence=["#E50914"])
        st.plotly_chart(fig, width="stretch")

    st.subheader("Top Customers by LTV")
    top = feat.nlargest(20, "customer_lifetime_value")[
        ["customer_id", "country", "plan_name", "customer_lifetime_value",
         "engagement_score", "churned", "segment_name"]
    ]
    st.dataframe(top, width="stretch")
