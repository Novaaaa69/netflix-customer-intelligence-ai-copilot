"""Churn Prediction — score a customer and explain risk factors.

Uses precomputed churn_probability from customer_features.csv so the page
works even when sklearn .pkl files are incompatible with the local version.
"""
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

# Optional: try loading the live model (fails gracefully on version mismatch)
model_status = "Using precomputed scores from feature store"
try:
    import joblib
    _model = joblib.load(MODELS / "churn_model.pkl")
    model_status = "Live model loaded successfully"
except Exception as e:
    model_status = f"Precomputed scores (model file not loaded: {type(e).__name__})"

st.caption(model_status)
st.markdown("Select a customer to view their churn probability, key risk drivers, and an AI-style explanation.")

customer_ids = sorted(feat["customer_id"].unique())
cid = st.selectbox("Customer ID", customer_ids, index=0)

row = feat[feat["customer_id"] == cid].iloc[0]

# Metrics
c1, c2, c3, c4 = st.columns(4)
prob = float(row.get("churn_probability", 0) or 0)
c1.metric("Churn Probability", f"{prob*100:.1f}%")
c2.metric("Actual Churned", "Yes" if int(row["churned"]) == 1 else "No")
c3.metric("Lifetime LTV", f"${float(row['customer_lifetime_value']):,.0f}")
c4.metric("Engagement Score", f"{float(row['engagement_score']):.2f}")

# Risk factors
st.subheader("Key Risk Factors")
factors = []
if float(row.get("days_since_last_activity", 0) or 0) > 30:
    factors.append(f"⚠️ Last activity **{int(row['days_since_last_activity'])} days** ago")
if float(row.get("failed_payment_count", 0) or 0) >= 1:
    factors.append(
        f"⚠️ **{int(row['failed_payment_count'])}** failed payment(s) "
        f"(rate {float(row.get('failed_payment_rate', 0) or 0)*100:.0f}%)"
    )
if float(row.get("support_ticket_count", 0) or 0) >= 2:
    factors.append(
        f"⚠️ **{int(row['support_ticket_count'])}** support tickets "
        f"(avg CSAT {float(row.get('avg_customer_satisfaction', 0) or 0):.1f})"
    )
if float(row.get("engagement_score", 1) or 1) < 0.4:
    factors.append(f"⚠️ Low engagement score (**{float(row['engagement_score']):.2f}**)")
if float(row.get("monthly_watch_time_trend", 0) or 0) < 0:
    factors.append(f"⚠️ Declining watch time trend (**{float(row['monthly_watch_time_trend']):.0f}** min)")
if float(row.get("customer_tenure_days", 999) or 999) < 90:
    factors.append(f"ℹ️ New customer — only **{int(row['customer_tenure_days'])}** days tenure")

if factors:
    for f in factors:
        st.markdown(f"- {f}")
else:
    st.success("No major risk flags detected for this customer.")

# AI-style explanation
st.subheader("AI Explanation")
risk_level = "HIGH" if prob > 0.65 else ("MEDIUM" if prob > 0.4 else "LOW")
explanation = (
    f"**Customer {cid}** has a **{risk_level}** churn risk ({prob*100:.1f}%). "
    f"They are on the **{row.get('plan_name', 'Unknown')}** plan with "
    f"**${float(row['customer_lifetime_value']):,.0f}** lifetime value and "
    f"**{int(row['customer_tenure_days'])}** days of tenure. "
)
if float(row.get("engagement_score", 1) or 1) < 0.45:
    explanation += f"Engagement is below average ({float(row['engagement_score']):.2f}). "
if float(row.get("failed_payment_count", 0) or 0) > 0:
    explanation += f"Billing reliability is a concern ({int(row['failed_payment_count'])} failed payments). "
if float(row.get("support_ticket_count", 0) or 0) >= 2:
    explanation += (
        f"Support history shows {int(row['support_ticket_count'])} tickets "
        f"with avg CSAT {float(row.get('avg_customer_satisfaction', 0) or 0):.1f}. "
    )
if prob > 0.5 and float(row["customer_lifetime_value"]) > float(feat["customer_lifetime_value"].median()):
    explanation += "**Recommendation:** High-value + elevated risk → prioritize personalized retention outreach."
elif prob > 0.5:
    explanation += "**Recommendation:** Consider an automated promotional offer or plan-downgrade save."
else:
    explanation += "**Recommendation:** Maintain standard engagement nurture; no urgent action needed."

st.info(explanation)

# Comparable customers
st.subheader("Similar Customers (same segment)")
if "segment_name" in feat.columns:
    same = feat[feat["segment_name"] == row.get("segment_name")]
    st.caption(f"Segment: **{row.get('segment_name')}** — {len(same):,} customers")
    cols = [c for c in ["customer_id", "country", "engagement_score", "customer_lifetime_value",
                        "churn_probability", "churned"] if c in same.columns]
    st.dataframe(same[cols].head(10), use_container_width=True)

st.subheader("Global Model Explainability (SHAP)")
shap_summary = ROOT / "images" / "shap_summary.png"
shap_bar = ROOT / "images" / "shap_bar.png"
c1, c2 = st.columns(2)
with c1:
    if shap_summary.exists():
        st.image(str(shap_summary), caption="SHAP summary plot")
    else:
        st.caption("SHAP summary image not found in images/.")
with c2:
    if shap_bar.exists():
        st.image(str(shap_bar), caption="SHAP mean |impact|")
    else:
        st.caption("SHAP bar image not found in images/.")
