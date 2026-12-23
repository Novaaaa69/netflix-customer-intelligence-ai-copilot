# Netflix Customer Intelligence, Churn Prediction & AI Analytics Copilot

**End-to-end Data Science · Analytics Engineering · Generative AI Capstone**

Modeled on Netflix's subscription business. Combines relational data engineering, SQL analytics, machine learning (churn · segmentation · CLV), and a six-capability LLM analytics copilot — delivered as a multi-page Streamlit application.

## Quick Start

```bash
cd Netflix_Customer_Intelligence_Platform
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
streamlit run app/dashboard.py
```

## Status

| Deliverable | Status |
|-------------|--------|
| Synthetic data + cleaning | Done |
| Feature store | Done |
| Schema + 37 SQL questions + solutions | Done |
| Churn model (AUC ~0.93) | Done |
| K-Means segmentation (4 clusters) | Done |
| CLV model (R2 ~0.82) | Done |
| AI Copilot (6 capabilities) | Done |
| Streamlit app (7 pages) | Done |
| EDA charts + SHAP | Done |
| Business insights report | Done |

## Troubleshooting

### TypeError on loading .pkl models
Sklearn version mismatch. The app uses precomputed scores from `customer_features.csv`. Optionally run:
```bash
python scripts/retrain_models.py
```
Prefer Python 3.10–3.12.

## License
Educational / portfolio use. All data is synthetic.
