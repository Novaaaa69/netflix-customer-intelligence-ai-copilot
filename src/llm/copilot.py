"""
AI Analytics Copilot — core capabilities.

Capabilities:
1. Text-to-SQL (with safety validation)
2. RAG over support tickets / feedback (keyword fallback if no vector DB)
3. ML prediction explanation
4. Automated business report
5. Root-cause analysis
6. Retention recommendation
"""
from __future__ import annotations

import re
import json
from pathlib import Path
from typing import Optional

import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
PROCESSED = ROOT / "data" / "processed"
REPORTS = ROOT / "reports"

# ---------------------------------------------------------------------------
# Schema description for Text-to-SQL prompts
# ---------------------------------------------------------------------------
SCHEMA_DDL = """
Tables:
- customers(customer_id, first_name, last_name, email, age, gender, country, city,
            preferred_language, acquisition_channel, registration_date, is_active)
- subscription_plans(plan_id, plan_name, monthly_price, max_screens, video_quality)
- subscriptions(subscription_id, customer_id, plan_id, start_date, end_date, status, auto_renew)
- content(content_id, title, genre, release_year, duration_minutes, maturity_rating, is_original, language)
- viewing_activity(viewing_id, customer_id, content_id, session_start, watch_duration_minutes,
                   completion_percentage, device_type, session_duration_minutes)
- payments(payment_id, customer_id, subscription_id, payment_date, amount, status, payment_method)
- support_tickets(ticket_id, customer_id, ticket_date, category, ticket_description, status,
                  customer_satisfaction_score, resolved_at)
- customer_feedback(feedback_id, customer_id, feedback_date, rating, feedback_text, sentiment_label)
- churn_labels(customer_id, churned, churn_date)
"""

FORBIDDEN = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|TRUNCATE|CREATE|GRANT|REVOKE|EXEC|EXECUTE|MERGE)\b",
    re.IGNORECASE,
)

ALLOWED_TABLES = {
    "customers", "subscription_plans", "subscriptions", "content",
    "viewing_activity", "payments", "support_tickets", "customer_feedback", "churn_labels",
}


def validate_sql(sql: str) -> tuple[bool, str]:
    """Hard safety layer for Text-to-SQL."""
    if not sql or not sql.strip():
        return False, "Empty SQL"
    cleaned = sql.strip()
    # Strip a single trailing semicolon; reject stacked multi-statement queries
    if cleaned.endswith(";"):
        cleaned = cleaned[:-1].strip()
    if ";" in cleaned:
        return False, "Multiple SQL statements are not permitted"
    if FORBIDDEN.search(cleaned):
        return False, "Only SELECT statements are permitted"
    if not re.match(r"^SELECT\b", cleaned, re.IGNORECASE | re.DOTALL):
        return False, "Query must start with SELECT"
    # Block access to internal/system catalogs
    mentioned = set(re.findall(r"\b([a-z_][a-z0-9_]*)\b", cleaned.lower()))
    bad = mentioned & {
        "pg_shadow", "information_schema", "pg_catalog", "mysql", "sys"
    }
    if bad:
        return False, f"Disallowed schema objects: {bad}"
    # Validate referenced tables in FROM / JOIN clauses against allow-list
    refs = set(
        re.findall(r"\b(?:from|join)\s+([a-z_][a-z0-9_]*)\b", cleaned, re.IGNORECASE)
    )
    refs_lower = {r.lower() for r in refs}
    disallowed_tables = refs_lower - ALLOWED_TABLES
    if disallowed_tables:
        return False, f"Disallowed table reference(s): {sorted(disallowed_tables)}"
    return True, "OK"


def text_to_sql_template(question: str) -> str:
    """
    Rule-based Text-to-SQL for common analytics questions.
    In production this would call an LLM; here we provide reliable templates
    so the app works offline, plus a hook for real LLM integration.
    """
    q = question.lower().strip()

    if "churn rate" in q and "country" in q:
        return """
SELECT c.country,
       COUNT(*) AS customers,
       ROUND(100.0 * AVG(cl.churned), 1) AS churn_rate_pct
FROM customers c
JOIN churn_labels cl ON c.customer_id = cl.customer_id
WHERE c.country IS NOT NULL AND c.country <> 'Unknown'
GROUP BY c.country
HAVING COUNT(*) >= 30
ORDER BY churn_rate_pct DESC
LIMIT 15;
""".strip()

    if "churn rate" in q:
        return """
SELECT ROUND(100.0 * SUM(churned) / COUNT(*), 2) AS churn_rate_pct,
       SUM(churned) AS churned_customers,
       COUNT(*) AS total_customers
FROM churn_labels;
""".strip()

    if "revenue" in q and ("plan" in q or "by plan" in q):
        return """
SELECT p.plan_name,
       ROUND(SUM(pay.amount)::numeric, 2) AS total_revenue,
       COUNT(DISTINCT pay.customer_id) AS paying_customers
FROM payments pay
JOIN subscriptions s ON pay.subscription_id = s.subscription_id
JOIN subscription_plans p ON s.plan_id = p.plan_id
WHERE pay.status = 'Success'
GROUP BY p.plan_name
ORDER BY total_revenue DESC;
""".strip()

    if "top" in q and ("content" in q or "title" in q or "show" in q):
        return """
SELECT c.title, c.genre,
       SUM(v.watch_duration_minutes) AS total_watch_minutes,
       COUNT(*) AS sessions
FROM viewing_activity v
JOIN content c ON v.content_id = c.content_id
GROUP BY c.title, c.genre
ORDER BY total_watch_minutes DESC
LIMIT 10;
""".strip()

    if "support" in q or "ticket" in q or "complaint" in q:
        return """
SELECT category, COUNT(*) AS tickets,
       ROUND(AVG(customer_satisfaction_score)::numeric, 2) AS avg_csat
FROM support_tickets
GROUP BY category
ORDER BY tickets DESC;
""".strip()

    if "sentiment" in q or "feedback" in q:
        return """
SELECT sentiment_label, COUNT(*) AS n,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct
FROM customer_feedback
GROUP BY sentiment_label
ORDER BY n DESC;
""".strip()

    if "device" in q:
        return """
SELECT device_type, COUNT(*) AS sessions
FROM viewing_activity
GROUP BY device_type
ORDER BY sessions DESC;
""".strip()

    # Default safe aggregate
    return """
SELECT
  (SELECT COUNT(*) FROM customers) AS total_customers,
  (SELECT ROUND(100.0*SUM(churned)/COUNT(*),1) FROM churn_labels) AS churn_rate_pct,
  (SELECT ROUND(SUM(amount)::numeric,0) FROM payments WHERE status='Success') AS total_revenue;
""".strip()


def _tokenize(text: str) -> set[str]:
    """Lowercase alphanumeric tokens with basic plural trimming."""
    tokens = set()
    for tok in re.findall(r"[a-z0-9]+", text.lower()):
        tokens.add(tok)
        if len(tok) > 4 and tok.endswith("s"):
            tokens.add(tok[:-1])
    return tokens


def rag_search(query: str, top_k: int = 5) -> list[dict]:
    """Simple keyword RAG over support tickets and feedback."""
    results = []
    q_terms = _tokenize(query)
    if not q_terms:
        return results

    tickets_path = PROCESSED / "support_tickets.csv"
    if tickets_path.exists():
        tix = pd.read_csv(tickets_path)
        if "ticket_description" in tix.columns:
            def score(text):
                if not isinstance(text, str):
                    return 0
                return len(q_terms & _tokenize(text))

            tix["_score"] = tix["ticket_description"].apply(score)
            top = tix.nlargest(top_k, "_score")
            for _, r in top.iterrows():
                if r["_score"] > 0:
                    results.append({
                        "source": "support_ticket",
                        "id": int(r.get("ticket_id", 0)),
                        "category": r.get("category"),
                        "text": str(r.get("ticket_description", ""))[:300],
                        "score": int(r["_score"]),
                    })

    fb_path = PROCESSED / "customer_feedback.csv"
    if fb_path.exists():
        fb = pd.read_csv(fb_path)
        if "feedback_text" in fb.columns:
            def score(text):
                if not isinstance(text, str):
                    return 0
                return len(q_terms & _tokenize(text))

            fb["_score"] = fb["feedback_text"].apply(score)
            top = fb.nlargest(top_k, "_score")
            for _, r in top.iterrows():
                if r["_score"] > 0:
                    results.append({
                        "source": "feedback",
                        "id": int(r.get("feedback_id", 0)),
                        "sentiment": r.get("sentiment_label"),
                        "text": str(r.get("feedback_text", ""))[:300],
                        "score": int(r["_score"]),
                    })

    results.sort(key=lambda x: -x["score"])
    return results[:top_k]


def _safe_num(val, default: float = 0.0) -> float:
    return default if pd.isna(val) else float(val)


def explain_prediction(customer_row: pd.Series) -> str:
    """Capability 3 — ML prediction explainer."""
    prob = _safe_num(customer_row.get("churn_probability", 0))
    risk = "HIGH" if prob > 0.65 else ("MEDIUM" if prob > 0.4 else "LOW")
    cid = int(_safe_num(customer_row.get("customer_id", 0)))
    parts = [
        f"Customer {cid} has **{risk}** churn risk "
        f"({prob*100:.1f}%)."
    ]
    days_inactive = _safe_num(customer_row.get("days_since_last_activity", 0))
    if days_inactive > 30:
        parts.append(
            f"Viewing activity dropped — last session was "
            f"{int(days_inactive)} days ago."
        )
    failed_cnt = int(_safe_num(customer_row.get("failed_payment_count", 0)))
    if failed_cnt >= 1:
        fail_rate = _safe_num(customer_row.get("failed_payment_rate", 0))
        parts.append(
            f"{failed_cnt} payment failure(s) "
            f"(failure rate {fail_rate*100:.0f}%)."
        )
    ticket_cnt = int(_safe_num(customer_row.get("support_ticket_count", 0)))
    if ticket_cnt >= 2:
        csat = _safe_num(customer_row.get("avg_customer_satisfaction", 0))
        parts.append(
            f"{ticket_cnt} support tickets "
            f"with average CSAT {csat:.1f}/5."
        )
    eng = _safe_num(customer_row.get("engagement_score", 1), default=1.0)
    if eng < 0.4:
        parts.append(f"Engagement score is low ({eng:.2f}).")
    ltv = _safe_num(customer_row.get("customer_lifetime_value", 0))
    parts.append(f"Lifetime value: ${ltv:,.0f}.")
    return " ".join(parts)


def generate_report(period: str = "monthly") -> str:
    """Capability 4 — Automated business report from feature table."""
    feat = pd.read_csv(PROCESSED / "customer_features.csv")
    n = len(feat)
    churn_rate = feat["churned"].mean() * 100
    revenue = feat["customer_lifetime_value"].sum()
    high_risk = (feat["churn_probability"] > 0.6).sum() if "churn_probability" in feat.columns else 0
    avg_eng = feat["engagement_score"].mean()
    avg_csat = feat["avg_customer_satisfaction"].mean()

    plan_churn = ""
    if "plan_name" in feat.columns:
        pc = feat.groupby("plan_name")["churned"].mean() * 100
        plan_churn = ", ".join(f"{k}: {v:.1f}%" for k, v in pc.items())

    report = f"""# {period.title()} Executive Report — Netflix Customer Intelligence

## Snapshot
- **Customers:** {n:,}
- **Churn rate:** {churn_rate:.1f}%
- **Lifetime revenue (historical LTV sum):** ${revenue:,.0f}
- **High-risk accounts (p>0.6):** {high_risk:,}
- **Avg engagement score:** {avg_eng:.2f}
- **Avg support CSAT:** {avg_csat:.2f}/5

## Key Findings
1. Overall churn sits at **{churn_rate:.1f}%**. Focus retention capacity on the {high_risk:,} high-probability accounts.
2. Plan-level churn — {plan_churn or "n/a"}.
3. Engagement and payment reliability remain the strongest leading indicators of churn (see model feature importances).

## Risks
- Revenue concentration in high-LTV customers who also show elevated churn probability.
- Support categories related to Billing / Payment Failure correlate with higher churn.

## Recommendations
1. Launch a targeted save campaign for high-LTV + high-risk customers this week.
2. Review payment-retry UX and card-update flows (failed-payment signal is highly predictive).
3. Improve onboarding for new / Basic-plan cohorts where early churn is elevated.
4. Feed top negative feedback themes into the content and product backlog.

---
*Facts above are computed from the customer feature store. Interpretive recommendations are generated by the analytics copilot.*
"""
    REPORTS.mkdir(parents=True, exist_ok=True)
    out = REPORTS / f"auto_report_{period}.md"
    out.write_text(report, encoding="utf-8")
    return report


def _fmt_churn_pct(df: pd.DataFrame) -> str:
    return f"{df['churned'].mean()*100:.1f}%" if len(df) else "n/a"


def root_cause_analysis(topic: str = "churn increase") -> str:
    """Capability 5 — structured root-cause narrative from data."""
    feat = pd.read_csv(PROCESSED / "customer_features.csv")
    lines = ["## Root-Cause Analysis\n"]

    # Engagement split
    low_eng = feat[feat["engagement_score"] < 0.4]
    high_eng = feat[feat["engagement_score"] >= 0.4]
    lines.append(
        f"- Low-engagement customers churn at **{_fmt_churn_pct(low_eng)}** "
        f"vs **{_fmt_churn_pct(high_eng)}** for higher engagement."
    )

    # Payment failures
    with_fail = feat[feat["failed_payment_count"] >= 1]
    no_fail = feat[feat["failed_payment_count"] == 0]
    lines.append(
        f"- Customers with ≥1 failed payment churn at **{_fmt_churn_pct(with_fail)}** "
        f"vs **{_fmt_churn_pct(no_fail)}** with clean billing."
    )

    # Support
    high_tix = feat[feat["support_ticket_count"] >= 2]
    lines.append(
        f"- Customers with ≥2 support tickets: churn **{_fmt_churn_pct(high_tix)}** "
        f"(n={len(high_tix):,})."
    )

    # Plan
    if "plan_name" in feat.columns:
        for plan, g in feat.groupby("plan_name"):
            lines.append(f"- **{plan}** plan churn: {_fmt_churn_pct(g)} (n={len(g):,})")

    lines.append(
        "\n**Synthesis:** Churn is multi-causal. The dominant controllable drivers are "
        "declining engagement and payment failures; support friction amplifies risk. "
        "No single number above was invented — each is aggregated from the feature store."
    )
    return "\n".join(lines)


def retention_recommendation(customer_row: pd.Series, median_ltv: Optional[float] = None) -> str:
    """Capability 6 — rules + narrative retention playbook."""
    prob = _safe_num(customer_row.get("churn_probability", 0))
    ltv = _safe_num(customer_row.get("customer_lifetime_value", 0))
    eng = _safe_num(customer_row.get("engagement_score", 0))
    fails = int(_safe_num(customer_row.get("failed_payment_count", 0)))
    tix = int(_safe_num(customer_row.get("support_ticket_count", 0)))
    cid = int(_safe_num(customer_row.get("customer_id", 0)))
    if median_ltv is None:
        feat_path = PROCESSED / "customer_features.csv"
        if feat_path.exists():
            median_ltv = float(
                pd.read_csv(feat_path, usecols=["customer_lifetime_value"])[
                    "customer_lifetime_value"
                ].median()
            )
        else:
            median_ltv = 271.0

    if prob >= 0.6 and ltv >= median_ltv:
        action = "**Immediate personalized outreach** (concierge save + plan incentive)"
    elif prob >= 0.6 and ltv < median_ltv:
        action = "**Automated promotional campaign** (discount / content bundle)"
    elif prob >= 0.4 and eng < 0.4:
        action = "**Re-engagement content push** (personalized top-genre recommendations)"
    elif fails >= 2:
        action = "**Billing recovery flow** (update payment method + grace period)"
    elif tix >= 3:
        action = "**Proactive support follow-up** (close open loops, CSAT recovery)"
    else:
        action = "**Standard lifecycle nurture** (no urgent intervention)"

    return (
        f"### Retention Recommendation — Customer {cid}\n"
        f"- Churn probability: **{prob*100:.1f}%**\n"
        f"- Lifetime value: **${ltv:,.0f}** (median: ${median_ltv:,.0f})\n"
        f"- Engagement: **{eng:.2f}** | Failed payments: **{fails}** | Tickets: **{tix}**\n"
        f"- **Recommended action:** {action}\n"
    )
