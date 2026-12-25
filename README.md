# Netflix Customer Intelligence, Churn Prediction & AI Analytics Copilot

**End-to-end Data Science · Analytics Engineering · Generative AI Capstone**

Modeled on Netflix's subscription business. Combines relational data engineering, SQL analytics, machine learning (churn · segmentation · CLV), and a six-capability LLM analytics copilot — delivered as a multi-page Streamlit application.

---

## 🚀 Live Demo

**Streamlit Cloud:** [Open the live app](https://novaaaa69-netflix-customer-intelligence-ai--appdashboard-9ydapl.streamlit.app/)

```
https://novaaaa69-netflix-customer-intelligence-ai--appdashboard-9ydapl.streamlit.app/
```

---

## Status

| Deliverable | Status |
|-------------|--------|
| Synthetic data (9 CSVs + intentional quality issues) | Done |
| Data cleaning pipeline | Done |
| Customer-level feature store | Done |
| PostgreSQL schema + 37 SQL questions + solutions | Done |
| Churn classification model (Gradient Boosting, AUC ~ 0.93) | Done |
| K-Means segmentation (4 business-named clusters) | Done |
| CLV regression (Random Forest, R2 ~ 0.81) | Done |
| AI Copilot (Text-to-SQL, RAG, Explainer, Reports, RCA, Retention) | Done |
| Streamlit app (7 pages) | Done |
| Automated test suite (`tests/test_platform.py`) | Done |
| Model evaluation report | Done |
| Dataset Dictionary + PRD | Done |
| **Live deployment (Streamlit Cloud)** | Done |

---

## Quick Start

```bash
cd Netflix_Customer_Intelligence_Platform

# macOS / Linux
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Launch the app (models and features already trained)
streamlit run app/dashboard.py
```

**Windows (PowerShell):**
```powershell
cd Netflix_Customer_Intelligence_Platform
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app/dashboard.py
```

### Re-train Models & Run Tests
```bash
# Re-train Churn, Segmentation & CLV models and refresh evaluation reports
python -m src.models.train

# Run automated smoke & integrity tests
pytest -v
```

### Optional: PostgreSQL

```bash
createdb netflix_intelligence
psql -d netflix_intelligence -f database/schema.sql
python database/load_data.py
# Run queries from database/sql_solutions.sql
```

---

## Project Structure

```
Netflix_Customer_Intelligence_Platform/
├── data/
│   ├── raw/                  # 9 original CSVs (with quality issues)
│   └── processed/            # Cleaned tables + customer_features.csv
├── database/
│   ├── schema.sql
│   ├── sql_business_questions.sql
│   ├── sql_solutions.sql
│   └── load_data.py
├── notebooks/
│   ├── 01_data_cleaning.ipynb
│   ├── 02_exploratory_analysis.ipynb
│   ├── 03_feature_engineering.ipynb
│   ├── 04_churn_prediction.ipynb
│   ├── 05_customer_segmentation.ipynb
│   └── 06_clv_prediction.ipynb
├── src/
│   ├── llm/copilot.py        # All 6 AI capabilities
│   ├── models/train.py       # Reproducible model training pipeline
│   └── utils/paths.py
├── app/
│   ├── dashboard.py
│   └── pages/                # 7 Streamlit pages
├── models/                   # Trained .pkl models
├── reports/                  # Evaluation + auto reports
├── tests/
│   └── test_platform.py      # Data, model, copilot & Streamlit smoke tests
├── documentation/
│   ├── PRD_*.docx
│   └── Dataset_Dictionary.md
├── requirements.txt
├── .env.example
└── README.md
```

---

## Model Performance

### Churn Classification (best: Gradient Boosting)
- ROC-AUC: **0.927**
- F1: **0.821**
- Top features: lifetime value, tenure, login frequency, failed-payment rate

### Segmentation (K=4)
| Segment | Profile |
|---------|---------|
| High-Value Loyal | High LTV ($502 avg), lower churn (~25%), long tenure |
| At-Risk Low-Engagement | Highest churn (~75%), lowest engagement |
| Newer / Developing | Shorter tenure (~527 days), lower churn (~26%) |
| Steady Core | Mid LTV ($347 avg), elevated churn (~52%), lowest CSAT |

### CLV Regression (best: Random Forest)
- R2: **0.815** | MAE: **56.6** | RMSE: **99.6**

---

## AI Copilot Capabilities

1. **Text-to-SQL** — NL → SELECT-only SQL with safety validation
2. **RAG** — Retrieval over support tickets + feedback
3. **Prediction Explainer** — Business-language churn explanations
4. **Automated Reports** — Weekly / monthly / quarterly briefs
5. **Root-Cause Analysis** — Data-backed driver breakdown
6. **Retention Advisor** — Rules + narrative playbook per customer

---

## Data Snapshot

| File | Rows |
|------|------|
| customers (deduped) | 8,048 |
| viewing_activity | ~631,000 |
| payments | ~202,000 |
| support_tickets | ~7,300 |
| customer_feedback | ~5,500 |
| churn_labels | 8,048 (~39% churn) |

---

## Portfolio Blurb

Designed and built a full-stack customer intelligence platform modeled on Netflix's subscription business: normalized PostgreSQL schema, 37 advanced SQL analyses, three production-style ML models (churn AUC 0.93, K-Means segmentation, CLV R2 0.82), and a generative-AI analytics copilot with secured text-to-SQL, RAG over support text, and automated retention recommendations — deployed via a multi-page Streamlit application.

**Live demo:** https://novaaaa69-netflix-customer-intelligence-ai--appdashboard-9ydapl.streamlit.app/

---

## License

Educational / portfolio use. All data is synthetic.
