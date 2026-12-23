# Data

## Included in this repo
- `processed/subscription_plans.csv`, `content.csv`, `churn_labels.csv`

## Full dataset (required to run Streamlit)
Extract from the project zip into `data/processed/`:
- **customer_features.csv** (required for the app)
- customers.csv, subscriptions.csv, support_tickets.csv, customer_feedback.csv
- payments.csv, viewing_activity.csv (optional for full SQL/RAG)

## Models
`.pkl` files are gitignored (sklearn version-specific). Generate locally:
```bash
python scripts/retrain_models.py
```
