# Model Evaluation Report

Generated: 2026-12-21T18:06:14.445457

**Customers:** 8,048  |  **Churn rate:** 38.7%

## Churn Classification

Best model: **GradientBoosting**

| Model | Accuracy | Precision | Recall | F1 | ROC-AUC |
|-------|----------|-----------|--------|-----|--------|
| LogisticRegression | 0.819 | 0.811 | 0.696 | 0.749 | 0.872 |
| RandomForest | 0.829 | 0.887 | 0.641 | 0.744 | 0.900 |
| GradientBoosting | 0.873 | 0.902 | 0.753 | 0.821 | 0.927 |

### Precision/Recall Tradeoff
In a retention-offer context, **recall is prioritized** — missing a high-value churner costs more than a false-positive outreach. The selected model balances both.

## Customer Segmentation

Optimal K = 4 (silhouette=0.215)

- **Segment 0: Steady Core** (n=1,011, churn=52.0%, avg LTV=$347)
- **Segment 1: At-Risk Low-Engagement** (n=1,588, churn=75.3%, avg LTV=$286)
- **Segment 2: Newer / Developing** (n=2,826, churn=26.4%, avg LTV=$199)
- **Segment 3: High-Value Loyal** (n=2,623, churn=24.8%, avg LTV=$502)

## Customer Lifetime Value

Best model: **RandomForest**

| Model | MAE | RMSE | R² |
|-------|-----|------|----|
| LinearRegression | 87.17 | 122.11 | 0.722 |
| RandomForest | 56.60 | 99.64 | 0.815 |
