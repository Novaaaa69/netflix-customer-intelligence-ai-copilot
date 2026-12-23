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
        st.plotly_chart(fig, use_container_width=True)
    with c2:
        st.subheader("Acquisition Channel")
        acq = feat["acquisition_channel"].value_counts().reset_index()
        acq.columns = ["channel", "count"]
        fig = px.bar(acq, x="channel", y="count", color="count", color_continuous_scale="Reds")
        st.plotly_chart(fig, use_container_width=True)
with tab2:
    st.subheader("Engagement vs Churn")
    fig = px.box(feat, x="churned", y="engagement_score", color="churned", color_discrete_sequence=["#44bb66", "#E50914"])
    st.plotly_chart(fig, use_container_width=True)
with tab3:
    st.subheader("Top Customers by LTV")
    top = feat.nlargest(20, "customer_lifetime_value")
    st.dataframe(top[["customer_id", "country", "plan_name", "customer_lifetime_value", "engagement_score", "churned", "segment_name"]].head(20) if "segment_name" in feat.columns else top.head(20), use_container_width=True)
