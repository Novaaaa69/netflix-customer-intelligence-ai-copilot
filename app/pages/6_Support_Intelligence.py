"""Support Intelligence — tickets, CSAT, sentiment trends."""
import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROCESSED = ROOT / "data" / "processed"

st.set_page_config(page_title="Support Intelligence", page_icon="🎧", layout="wide")
st.title("🎧 Support Intelligence")

@st.cache_data
def load():
    tix = pd.read_csv(PROCESSED / "support_tickets.csv")
    fb = pd.read_csv(PROCESSED / "customer_feedback.csv")
    return tix, fb

tickets, feedback = load()

c1, c2, c3 = st.columns(3)
c1.metric("Total Tickets", f"{len(tickets):,}")
c2.metric("Avg CSAT", f"{tickets['customer_satisfaction_score'].mean():.2f}")
open_cnt = tickets[tickets["status"].isin(["Open", "In Progress"])].shape[0]
c3.metric("Open / In Progress", f"{open_cnt:,}")

col1, col2 = st.columns(2)
with col1:
    st.subheader("Tickets by Category")
    cat = tickets["category"].value_counts().reset_index()
    cat.columns = ["category", "count"]
    fig = px.bar(cat, x="category", y="count", color="count", color_continuous_scale="Reds")
    st.plotly_chart(fig, width="stretch")

with col2:
    st.subheader("CSAT by Category")
    csat = (
        tickets.dropna(subset=["customer_satisfaction_score"])
        .groupby("category")["customer_satisfaction_score"]
        .mean()
        .reset_index()
        .sort_values("customer_satisfaction_score")
    )
    fig = px.bar(csat, x="category", y="customer_satisfaction_score",
                 color="customer_satisfaction_score", color_continuous_scale="RdYlGn")
    st.plotly_chart(fig, width="stretch")

st.subheader("Feedback Sentiment")
sent = feedback["sentiment_label"].value_counts().reset_index()
sent.columns = ["sentiment", "count"]
fig = px.pie(sent, names="sentiment", values="count", hole=0.4,
             color_discrete_sequence=["#44bb66", "#aaaaaa", "#E50914"])
st.plotly_chart(fig, width="stretch")

st.subheader("Sample Negative Feedback")
neg = feedback[feedback["sentiment_label"] == "Negative"][["feedback_date", "rating", "feedback_text"]].head(15)
st.dataframe(neg, width="stretch")

st.subheader("Search Tickets")
term = st.text_input("Keyword search in ticket descriptions")
if term:
    mask = tickets["ticket_description"].str.contains(term, case=False, na=False)
    st.write(f"{mask.sum()} matching tickets")
    st.dataframe(
        tickets.loc[mask, ["ticket_id", "category", "status", "customer_satisfaction_score", "ticket_description"]].head(20),
        width="stretch",
    )
