"""Churn Prediction — uses precomputed scores (sklearn-version safe)."""
import streamlit as st
import pandas as pd
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROCESSED = ROOT / "data" / "processed"
MODELS = ROOT / "models"

st.set_page_config(page_title="Churn Prediction", page_icon="⚠️", layout="wide")
st.title("⚠️ Churn Prediction")

@st.cache_data
def load_feat():
    return pd.read_csv(PROCESSED / "customer_features.csv")

feat = load_feat()
model_status = "Using precomputed scores from feature store"
try:
    import joblib
    _model = joblib.load(MODELS / "churn_model.pkl")
    model_status = "Live model loaded successfully"
except Exception as e:
    model_status = f"Precomputed scores (model file not loaded: {type(e).__name__})"

st.caption(model_status)
customer_ids = sorted(feat["customer_id"].unique())
cid = st.selectbox("Customer ID", customer_ids, index=0)
row = feat[feat["customer_id"] == cid].iloc[0]

c1, c2, c3, c4 = st.columns(4)
prob = float(row.get("churn_probability", 0) or 0)
c1.metric("Churn Probability", f"{prob*100:.1f}%")
c2.metric("Actual Churned", "Yes" if int(row["churned"]) == 1 else "No")
c3.metric("Lifetime LTV", f"${float(row['customer_lifetime_value']):,.0f}")
c4.metric("Engagement Score", f"{float(row['engagement_score']):.2f}")

st.subheader("AI Explanation")
risk_level = "HIGH" if prob > 0.65 else ("MEDIUM" if prob > 0.4 else "LOW")
st.info(f"**Customer {cid}** has **{risk_level}** churn risk ({prob*100:.1f}%). Plan: {row.get('plan_name','?')}. LTV: ${float(row['customer_lifetime_value']):,.0f}.")
