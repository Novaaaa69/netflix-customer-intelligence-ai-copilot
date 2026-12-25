"""Automated smoke and integrity tests for the Netflix Customer Intelligence Platform."""
from pathlib import Path
import json
import re
import sys
import warnings

import joblib
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.llm import copilot
from src.utils.paths import DATA_PROCESSED, MODELS, REPORTS


# ---------------------------------------------------------------------------
# Data integrity
# ---------------------------------------------------------------------------

EXPECTED_TABLES = [
    "subscription_plans.csv",
    "customers.csv",
    "content.csv",
    "subscriptions.csv",
    "viewing_activity.csv",
    "payments.csv",
    "support_tickets.csv",
    "customer_feedback.csv",
    "churn_labels.csv",
    "customer_features.csv",
]


def test_processed_files_exist():
    for fname in EXPECTED_TABLES:
        fpath = DATA_PROCESSED / fname
        assert fpath.exists(), f"Missing processed file: {fpath}"


def test_customer_features_quality():
    feat = pd.read_csv(DATA_PROCESSED / "customer_features.csv")
    assert len(feat) == 8048
    assert feat["customer_id"].is_unique
    assert feat.isna().sum().sum() == 0
    assert set(feat["churned"].unique()) == {0, 1}
    assert set(feat["segment_name"].unique()) == {
        "High-Value Loyal",
        "At-Risk Low-Engagement",
        "Newer / Developing",
        "Steady Core",
    }
    assert feat["churn_probability"].between(0, 1).all()


# ---------------------------------------------------------------------------
# ML model artifacts (must load cleanly with NO version warnings)
# ---------------------------------------------------------------------------

MODEL_FILES = [
    "churn_model.pkl",
    "churn_encoders.pkl",
    "clv_model.pkl",
    "clv_features.pkl",
    "segmentation_model.pkl",
    "segmentation_scaler.pkl",
    "segmentation_features.pkl",
    "segment_names.pkl",
]


@pytest.mark.parametrize("fname", MODEL_FILES)
def test_model_artifacts_load_cleanly(fname):
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        obj = joblib.load(MODELS / fname)
        assert obj is not None
        assert not [w for w in caught if "InconsistentVersionWarning" in str(w.category)]


def test_churn_model_inference_and_metrics():
    model = joblib.load(MODELS / "churn_model.pkl")
    enc = joblib.load(MODELS / "churn_encoders.pkl")
    feat = pd.read_csv(DATA_PROCESSED / "customer_features.csv").head(20)
    X = feat[enc["feature_cols"]].copy()
    for key, col, out_col, fill in [
        ("gender", "gender", "gender_enc", "Unknown"),
        ("country", "country", "country_enc", "Unknown"),
        ("acq", "acquisition_channel", "acq_enc", "Unknown"),
        ("plan", "plan_name", "plan_enc", "Standard"),
    ]:
        le = enc[key]
        classes = set(le.classes_)
        X[out_col] = feat[col].fillna(fill).astype(str).apply(
            lambda v: int(le.transform([v])[0]) if v in classes else -1
        )
    proba = model.predict_proba(X)[:, 1]
    assert len(proba) == 20
    assert ((proba >= 0) & (proba <= 1)).all()


def test_evaluation_reports_consistent():
    data = json.loads((REPORTS / "model_evaluation.json").read_text(encoding="utf-8"))
    assert data["churn_model"]["metrics"][data["churn_model"]["best_model"]]["roc_auc"] >= 0.90
    assert data["clv_model"]["metrics"][data["clv_model"]["best_model"]]["r2"] >= 0.78
    seg_names = set(data["segmentation"]["segment_names"].values())
    assert seg_names == {
        "High-Value Loyal",
        "At-Risk Low-Engagement",
        "Newer / Developing",
        "Steady Core",
    }


# ---------------------------------------------------------------------------
# AI Copilot capabilities
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("question", [
    "What is the churn rate by country?",
    "Overall churn rate",
    "Revenue by plan",
    "Top watched content",
    "Support tickets by category",
    "Feedback sentiment",
    "Viewing by device",
    "General summary",
])
def test_text_to_sql_valid(question):
    sql = copilot.text_to_sql_template(question)
    ok, msg = copilot.validate_sql(sql)
    assert ok, f"Template failed validation for {question!r}: {msg}"


@pytest.mark.parametrize("bad_sql", [
    "",
    "DROP TABLE customers;",
    "DELETE FROM customers WHERE customer_id = 1;",
    "SELECT * FROM customers; DROP TABLE customers;",
    "SELECT * FROM pg_shadow;",
    "SELECT * FROM secret_table;",
    "INSERT INTO customers VALUES (1);",
])
def test_validate_sql_blocks_unsafe(bad_sql):
    ok, _ = copilot.validate_sql(bad_sql)
    assert not ok, f"Unsafe SQL was not blocked: {bad_sql!r}"


def test_rag_search_and_explainers():
    hits = copilot.rag_search("payment failures", top_k=5)
    assert len(hits) > 0
    assert all("text" in h and "source" in h for h in hits)

    feat = pd.read_csv(DATA_PROCESSED / "customer_features.csv")
    row = feat.iloc[0]
    exp = copilot.explain_prediction(row)
    assert "churn risk" in exp
    rec = copilot.retention_recommendation(row)
    assert "Recommended action" in rec

    rca = copilot.root_cause_analysis()
    assert "Root-Cause Analysis" in rca
    assert not re.search(r"\bnan\b", rca, re.IGNORECASE)

    report = copilot.generate_report("monthly")
    assert "Executive Report" in report
    assert (REPORTS / "auto_report_monthly.md").exists()


# ---------------------------------------------------------------------------
# Streamlit pages smoke tests
# ---------------------------------------------------------------------------

STREAMLIT_PAGES = [
    "app/dashboard.py",
    "app/pages/1_Executive_Dashboard.py",
    "app/pages/2_Customer_Analytics.py",
    "app/pages/3_Churn_Prediction.py",
    "app/pages/4_Customer_Segmentation.py",
    "app/pages/5_AI_Analytics_Copilot.py",
    "app/pages/6_Support_Intelligence.py",
    "app/pages/7_Automated_Reports.py",
]


@pytest.mark.parametrize("page", STREAMLIT_PAGES)
def test_streamlit_page_renders_without_exceptions(page):
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(str(ROOT / page), default_timeout=30)
    at.run()
    assert not at.exception, f"{page} raised exceptions: {[e.value for e in at.exception]}"
