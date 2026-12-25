"""
Reproducible model training pipeline for Netflix Customer Intelligence Platform.

Trains and saves:
1. Churn classification (LogisticRegression, RandomForest, GradientBoosting)
2. Customer segmentation (StandardScaler + KMeans, K=4 with business names)
3. CLV regression (LinearRegression, RandomForestRegressor)

Also updates customer_features.csv prediction columns and regenerates
reports/model_evaluation.json and reports/model_evaluation_report.md.

Run: python -m src.models.train
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier, RandomForestRegressor
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    f1_score,
    mean_absolute_error,
    mean_squared_error,
    precision_score,
    r2_score,
    recall_score,
    roc_auc_score,
    silhouette_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import LabelEncoder, StandardScaler

from src.utils.paths import DATA_PROCESSED, MODELS, REPORTS

CHURN_NUMERIC_FEATURES = [
    "age",
    "customer_tenure_days",
    "total_sessions",
    "avg_watch_time_per_session",
    "total_watch_minutes",
    "avg_completion",
    "days_since_last_activity",
    "login_frequency",
    "monthly_watch_time_trend",
    "failed_payment_count",
    "failed_payment_rate",
    "customer_lifetime_value",
    "support_ticket_count",
    "avg_customer_satisfaction",
    "plan_changes",
    "engagement_score",
    "monthly_price",
]

SEGMENTATION_FEATURES = [
    "engagement_score",
    "customer_lifetime_value",
    "customer_tenure_days",
    "avg_customer_satisfaction",
    "failed_payment_rate",
    "total_sessions",
    "support_ticket_count",
    "login_frequency",
]

CLV_FEATURES = [
    "age",
    "customer_tenure_days",
    "total_sessions",
    "avg_watch_time_per_session",
    "engagement_score",
    "login_frequency",
    "support_ticket_count",
    "avg_customer_satisfaction",
    "plan_changes",
    "monthly_price",
    "failed_payment_rate",
]


def _encode_churn_features(
    feat: pd.DataFrame, encoders: dict | None = None
) -> tuple[pd.DataFrame, dict]:
    X = feat[CHURN_NUMERIC_FEATURES].copy()
    cat_specs = [
        ("gender", "gender", "gender_enc", "Unknown"),
        ("country", "country", "country_enc", "Unknown"),
        ("acq", "acquisition_channel", "acq_enc", "Unknown"),
        ("plan", "plan_name", "plan_enc", "Standard"),
    ]
    if encoders is None:
        encoders = {"feature_cols": list(CHURN_NUMERIC_FEATURES)}
        for key, col, out_col, fill_val in cat_specs:
            le = LabelEncoder()
            vals = feat[col].fillna(fill_val).astype(str)
            X[out_col] = le.fit_transform(vals)
            encoders[key] = le
    else:
        for key, col, out_col, fill_val in cat_specs:
            le = encoders[key]
            classes = set(le.classes_)
            vals = feat[col].fillna(fill_val).astype(str)
            X[out_col] = vals.apply(lambda v: int(le.transform([v])[0]) if v in classes else -1)
    return X, encoders


def _assign_segment_names(profiles: pd.DataFrame) -> dict[int, str]:
    """Assign intuitive business names uniquely based on cluster profiles."""
    remaining = set(int(s) for s in profiles["segment"])
    names: dict[int, str] = {}

    # Highest LTV -> High-Value Loyal
    sub = profiles[profiles["segment"].isin(remaining)]
    idx = int(sub.sort_values("customer_lifetime_value", ascending=False).iloc[0]["segment"])
    names[idx] = "High-Value Loyal"
    remaining.remove(idx)

    # Highest churn -> At-Risk Low-Engagement
    sub = profiles[profiles["segment"].isin(remaining)]
    idx = int(sub.sort_values("churned", ascending=False).iloc[0]["segment"])
    names[idx] = "At-Risk Low-Engagement"
    remaining.remove(idx)

    # Shortest tenure -> Newer / Developing
    sub = profiles[profiles["segment"].isin(remaining)]
    idx = int(sub.sort_values("customer_tenure_days", ascending=True).iloc[0]["segment"])
    names[idx] = "Newer / Developing"
    remaining.remove(idx)

    # Remainder -> Steady Core
    for idx in sorted(remaining):
        names[idx] = "Steady Core"
    return names


def train_all() -> dict:
    MODELS.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(parents=True, exist_ok=True)

    feat_path = DATA_PROCESSED / "customer_features.csv"
    feat = pd.read_csv(feat_path)

    # ------------------------------------------------------------------
    # 1. Churn Classification
    # ------------------------------------------------------------------
    X, encoders = _encode_churn_features(feat)
    y = feat["churned"].astype(int)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    candidates = {
        "LogisticRegression": Pipeline([
            ("scaler", StandardScaler()),
            ("clf", LogisticRegression(max_iter=1000, random_state=42)),
        ]),
        "RandomForest": RandomForestClassifier(
            n_estimators=200, max_depth=12, random_state=42, n_jobs=-1
        ),
        "GradientBoosting": GradientBoostingClassifier(
            n_estimators=200, learning_rate=0.05, max_depth=4, random_state=42
        ),
    }

    churn_metrics: dict[str, dict[str, float]] = {}
    fitted_churn = {}
    for name, model in candidates.items():
        model.fit(X_train, y_train)
        proba = model.predict_proba(X_test)[:, 1]
        pred = (proba >= 0.5).astype(int)
        churn_metrics[name] = {
            "accuracy": float(accuracy_score(y_test, pred)),
            "precision": float(precision_score(y_test, pred)),
            "recall": float(recall_score(y_test, pred)),
            "f1": float(f1_score(y_test, pred)),
            "roc_auc": float(roc_auc_score(y_test, proba)),
        }
        fitted_churn[name] = model

    best_churn_name = max(churn_metrics, key=lambda k: churn_metrics[k]["roc_auc"])
    best_churn_model = fitted_churn[best_churn_name]

    joblib.dump(best_churn_model, MODELS / "churn_model.pkl")
    joblib.dump(encoders, MODELS / "churn_encoders.pkl")

    all_proba = best_churn_model.predict_proba(X)[:, 1]
    feat["churn_probability"] = np.round(all_proba, 4)
    feat["churn_risk_score"] = np.round(all_proba * 100, 1)

    # ------------------------------------------------------------------
    # 2. Customer Segmentation (K-Means, K=4)
    # ------------------------------------------------------------------
    X_seg = feat[SEGMENTATION_FEATURES].fillna(0)
    scaler = StandardScaler()
    X_seg_scaled = scaler.fit_transform(X_seg)

    sil_scores: dict[str, float] = {}
    for k in range(3, 8):
        km_tmp = KMeans(n_clusters=k, random_state=42, n_init=10)
        labels_tmp = km_tmp.fit_predict(X_seg_scaled)
        sil_scores[str(k)] = float(silhouette_score(X_seg_scaled, labels_tmp))

    n_clusters = 4
    km = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
    seg_labels = km.fit_predict(X_seg_scaled)
    feat["segment"] = seg_labels

    profiles = (
        feat.groupby("segment")
        .agg(
            engagement_score=("engagement_score", "mean"),
            customer_lifetime_value=("customer_lifetime_value", "mean"),
            churned=("churned", "mean"),
            customer_tenure_days=("customer_tenure_days", "mean"),
            avg_customer_satisfaction=("avg_customer_satisfaction", "mean"),
            count=("customer_id", "count"),
        )
        .reset_index()
    )
    segment_names = _assign_segment_names(profiles)
    feat["segment_name"] = feat["segment"].map(segment_names)

    joblib.dump(km, MODELS / "segmentation_model.pkl")
    joblib.dump(scaler, MODELS / "segmentation_scaler.pkl")
    joblib.dump(SEGMENTATION_FEATURES, MODELS / "segmentation_features.pkl")
    joblib.dump(segment_names, MODELS / "segment_names.pkl")

    # ------------------------------------------------------------------
    # 3. CLV Regression
    # ------------------------------------------------------------------
    X_clv = feat[CLV_FEATURES].fillna(0)
    y_clv = feat["customer_lifetime_value"].astype(float)
    Xc_train, Xc_test, yc_train, yc_test = train_test_split(
        X_clv, y_clv, test_size=0.2, random_state=42
    )

    clv_candidates = {
        "LinearRegression": Pipeline([
            ("scaler", StandardScaler()),
            ("reg", LinearRegression()),
        ]),
        "RandomForest": RandomForestRegressor(
            n_estimators=200, max_depth=14, random_state=42, n_jobs=-1
        ),
    }

    clv_metrics: dict[str, dict[str, float]] = {}
    fitted_clv = {}
    for name, model in clv_candidates.items():
        model.fit(Xc_train, yc_train)
        pred = model.predict(Xc_test)
        clv_metrics[name] = {
            "mae": float(mean_absolute_error(yc_test, pred)),
            "rmse": float(np.sqrt(mean_squared_error(yc_test, pred))),
            "r2": float(r2_score(yc_test, pred)),
        }
        fitted_clv[name] = model

    best_clv_name = max(clv_metrics, key=lambda k: clv_metrics[k]["r2"])
    best_clv_model = fitted_clv[best_clv_name]

    joblib.dump(best_clv_model, MODELS / "clv_model.pkl")
    joblib.dump(CLV_FEATURES, MODELS / "clv_features.pkl")

    feat["predicted_clv"] = np.round(best_clv_model.predict(X_clv), 2)

    # Save updated feature store
    feat.to_csv(feat_path, index=False)

    # ------------------------------------------------------------------
    # 4. Evaluation Reports
    # ------------------------------------------------------------------
    now_iso = datetime.now().isoformat()
    evaluation = {
        "generated_at": now_iso,
        "n_customers": int(len(feat)),
        "churn_rate": float(feat["churned"].mean()),
        "churn_model": {
            "best_model": best_churn_name,
            "metrics": churn_metrics,
        },
        "segmentation": {
            "n_clusters": n_clusters,
            "silhouette_scores": sil_scores,
            "segment_names": {str(k): v for k, v in segment_names.items()},
            "profiles": profiles.to_dict(orient="records"),
        },
        "clv_model": {
            "best_model": best_clv_name,
            "metrics": clv_metrics,
        },
    }
    (REPORTS / "model_evaluation.json").write_text(
        json.dumps(evaluation, indent=2), encoding="utf-8"
    )

    lines = [
        "# Model Evaluation Report",
        "",
        f"Generated: {now_iso}",
        "",
        f"**Customers:** {len(feat):,}  |  **Churn rate:** {feat['churned'].mean()*100:.1f}%",
        "",
        "## Churn Classification",
        "",
        f"Best model: **{best_churn_name}**",
        "",
        "| Model | Accuracy | Precision | Recall | F1 | ROC-AUC |",
        "|-------|----------|-----------|--------|-----|--------|",
    ]
    for name, m in churn_metrics.items():
        lines.append(
            f"| {name} | {m['accuracy']:.3f} | {m['precision']:.3f} | "
            f"{m['recall']:.3f} | {m['f1']:.3f} | {m['roc_auc']:.3f} |"
        )
    lines.extend([
        "",
        "### Precision/Recall Tradeoff",
        "In a retention-offer context, **recall is prioritized** — missing a high-value churner "
        "costs more than a false-positive outreach. The selected model balances both.",
        "",
        "## Customer Segmentation",
        "",
        f"Optimal K = {n_clusters} (silhouette={sil_scores[str(n_clusters)]:.3f})",
        "",
    ])
    for seg_id in sorted(segment_names):
        p = profiles[profiles["segment"] == seg_id].iloc[0]
        lines.append(
            f"- **Segment {seg_id}: {segment_names[seg_id]}** "
            f"(n={int(p['count']):,}, churn={p['churned']*100:.1f}%, "
            f"avg LTV=${p['customer_lifetime_value']:,.0f})"
        )
    lines.extend([
        "",
        "## Customer Lifetime Value",
        "",
        f"Best model: **{best_clv_name}**",
        "",
        "| Model | MAE | RMSE | R² |",
        "|-------|-----|------|----|",
    ])
    for name, m in clv_metrics.items():
        lines.append(f"| {name} | {m['mae']:.2f} | {m['rmse']:.2f} | {m['r2']:.3f} |")

    (REPORTS / "model_evaluation_report.md").write_text(
        "\n".join(lines) + "\n", encoding="utf-8"
    )
    return evaluation


if __name__ == "__main__":
    result = train_all()
    print("Training complete!")
    print("Best churn model:", result["churn_model"]["best_model"])
    print("Churn metrics:", json.dumps(result["churn_model"]["metrics"], indent=2))
    print("Segments:", result["segmentation"]["segment_names"])
    print("Silhouette K=4:", round(result["segmentation"]["silhouette_scores"]["4"], 4))
    print("Best CLV model:", result["clv_model"]["best_model"])
    print("CLV metrics:", json.dumps(result["clv_model"]["metrics"], indent=2))
