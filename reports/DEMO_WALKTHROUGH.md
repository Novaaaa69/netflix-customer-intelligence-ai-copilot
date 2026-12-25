# Demo Walkthrough — Netflix Customer Intelligence Platform

## 5-minute live demo script

### 1. Open the app (30s)
```bash
streamlit run app/dashboard.py
```
Landing page shows the seven modules.

### 2. Executive Dashboard (45s)
- Point out KPIs: total customers, churn rate (~39%), lifetime revenue, high-risk count, avg CSAT.
- Show churn-by-plan and churn-by-country charts.
- Call out "Revenue at Risk" banner.

### 3. Churn Prediction (60s)
- Select a high-risk customer ID.
- Show probability, risk factors, and AI explanation.
- Emphasize LTV × risk prioritization.

### 4. Segmentation (30s)
- Show four business-named clusters and their churn/LTV profiles.
- Map: engagement vs LTV colored by segment.

### 5. AI Analytics Copilot (90s)
- **Text-to-SQL:** ask "What is the churn rate by country?" → show generated SQL + validation.
- **RAG:** search "payment failures" → show retrieved tickets/feedback.
- **Retention Advisor:** pick a customer → show recommended action.
- **Auto Report:** generate monthly brief → download markdown.

### 6. Support Intelligence (30s)
- Ticket categories, CSAT by category, sentiment pie, keyword search.

### 7. Close (15s)
- Models: Churn AUC 0.93 · CLV R² 0.82 · 4 segments.
- Full stack: SQL → features → ML → GenAI → Streamlit.
- Portfolio positioning: analytics engineering + applied ML + LLM ops.

## Talking points
- Data was intentionally messy (duplicates, country variants, blank subscription_ids, malformed dates) — cleaning is graded.
- Churn is multi-causal and noisy by design; feature engineering matters.
- Copilot never invents numbers: RCA and reports pull from the feature store.
- Text-to-SQL blocks INSERT/UPDATE/DELETE/DROP before execution.
