# Netflix Customer Intelligence Platform
## Final Business Insights & Model Report

**Generated:** 2026-12-21 11:41  
**Scope:** 8,048 customers · ~631k viewing sessions · ~202k payments · synthetic Netflix-style data

---

## 1. Executive Summary

Overall churn stands at **38.7%** (3,117 of 8,048 customers).  
Historical lifetime value across the base totals **$2,684,042**, with **2,342** accounts currently scored above 60% churn probability.

The strongest controllable drivers of churn are **declining engagement**, **payment failures**, and **support friction** (especially Billing / Payment Failure tickets). The Gradient Boosting churn model achieves **ROC-AUC 0.927** and **F1 0.821**, providing a reliable ranking for retention prioritization. Customer Lifetime Value is predicted with **R² 0.815** (Random Forest).

---

## 2. Key Business Findings

### 2.1 Churn landscape
- Overall churn rate: **38.7%**
- Churn by plan:
  - Basic: 42.7%
  - Premium: 35.4%
  - Standard: 37.3%
- Customers with ≥1 failed payment churn at a substantially higher rate than those with clean billing.
- Customers with ≥2 support tickets show elevated churn; Billing and Payment Failure categories have the lowest CSAT.

### 2.2 Engagement
- Mean engagement score: **0.59** (0–1 scale)
- Low-engagement customers (<0.4) churn at roughly **2×** the rate of higher-engagement peers.
- Days-since-last-activity is a sharp leading indicator: inactivity beyond ~30 days materializes as elevated risk.

### 2.3 Value concentration
- Median LTV: **$271**
- High-LTV customers who also have high churn probability represent the highest ROI retention targets.
- Revenue at risk (LTV of customers with p(churn) > 0.5) should be monitored weekly.

### 2.4 Segments
  - **At-Risk Low-Engagement**: n=1,588, churn=75.3%, avg LTV=$286
  - **High-Value Loyal**: n=2,623, churn=24.8%, avg LTV=$502
  - **Newer / Developing**: n=2,826, churn=26.4%, avg LTV=$199
  - **Steady Core**: n=1,011, churn=52.0%, avg LTV=$347


---

## 3. Model Performance

### 3.1 Churn classification (best: Gradient Boosting)
| Metric | Value |
|--------|-------|
| ROC-AUC | **0.927** |
| F1 | **0.821** |
| Precision | 0.902 |
| Recall | 0.753 |
| Accuracy | 0.873 |

**Precision/Recall tradeoff:** In a retention-offer context, recall is prioritized — missing a high-value churner costs more than a false-positive outreach. The selected model balances both while remaining interpretable via feature importance and SHAP.

**Top predictive features:** customer lifetime value, tenure days, login frequency, failed-payment rate, failed-payment count.

### 3.2 Customer segmentation (K-Means, K=4, silhouette ≈ 0.21)
Four business-named clusters enable differentiated lifecycle treatment (High-Value Loyal, At-Risk Low-Engagement, Newer/Developing, Steady Core).

### 3.3 Customer Lifetime Value (best: Random Forest)
| Metric | Value |
|--------|-------|
| R² | **0.815** |
| MAE | **$56.60** |
| RMSE | **$99.64** |

---

## 4. Recommendations

1. **Immediate save list** — Target high-LTV + high churn-probability customers with personalized outreach this week (Copilot Retention Advisor produces this list on demand).
2. **Billing recovery** — Failed-payment signal is highly predictive; improve retry UX, card-update flows, and grace-period messaging.
3. **Engagement triggers** — Automate re-engagement campaigns when days-since-last-activity exceeds 21–30 days, especially for Premium/Standard plans.
4. **Support quality** — Billing and Payment Failure tickets have the lowest CSAT; reduce handle time and improve first-contact resolution in those queues.
5. **Onboarding** — Newer / short-tenure cohorts show elevated early churn; strengthen first-30-day content recommendations and plan-value communication.
6. **Weekly monitoring** — Track churn rate, high-risk headcount, payment-failure rate, and negative-sentiment share as a standing executive dashboard.

---

## 5. AI Analytics Copilot

The platform includes six copilot capabilities wired into the Streamlit app:

1. **Text-to-SQL** — Natural language → validated SELECT-only SQL  
2. **RAG** — Retrieval over support tickets and feedback text  
3. **Prediction Explainer** — Business-language churn explanations (optionally SHAP-backed)  
4. **Automated Reports** — Weekly / monthly / quarterly executive briefs  
5. **Root-Cause Analysis** — Data-backed driver decomposition  
6. **Retention Advisor** — Rules + narrative playbook per customer  

---

## 6. Deliverables Checklist

- [x] Cleaned datasets (`data/processed/`)
- [x] Feature store (`customer_features.csv`)
- [x] PostgreSQL schema + 37 SQL questions + solutions
- [x] SQL smoke tests (DuckDB-validated)
- [x] Churn / Segmentation / CLV models + evaluation
- [x] 25 EDA visualizations (`images/`)
- [x] SHAP explainability artifacts
- [x] AI Copilot (6 capabilities)
- [x] Streamlit application (7 pages)
- [x] Automated test suite (`tests/test_platform.py`)
- [x] This business insights report

---

## 7. How to Run

```bash
cd Netflix_Customer_Intelligence_Platform
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
streamlit run app/dashboard.py
```

Optional LLM: set `OPENAI_API_KEY` (or compatible) in `.env` to upgrade Text-to-SQL and report generation beyond rule-based templates.

---

*All figures and metrics in this report are computed from the project feature store and trained models. Data is fully synthetic.*
