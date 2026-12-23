#!/usr/bin/env python3
"""Retrain models with your local scikit-learn. Run: python scripts/retrain_models.py"""
import warnings
warnings.filterwarnings("ignore")
from pathlib import Path
import numpy as np
import pandas as pd
import joblib
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.ensemble import GradientBoostingClassifier, RandomForestRegressor
from sklearn.cluster import KMeans
from sklearn.metrics import roc_auc_score, r2_score

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
MODELS = ROOT / "models"
MODELS.mkdir(exist_ok=True)

feat = pd.read_csv(PROCESSED / "customer_features.csv")
feature_cols = ["age", "customer_tenure_days", "total_sessions", "avg_watch_time_per_session",
    "total_watch_minutes", "avg_completion", "days_since_last_activity", "login_frequency",
    "monthly_watch_time_trend", "failed_payment_count", "failed_payment_rate",
    "customer_lifetime_value", "support_ticket_count", "avg_customer_satisfaction",
    "plan_changes", "engagement_score", "monthly_price"]
for c in feature_cols:
    if c not in feat.columns:
        feat[c] = 0

le_gender, le_country, le_acq, le_plan = LabelEncoder(), LabelEncoder(), LabelEncoder(), LabelEncoder()
X = feat[feature_cols].fillna(0).copy()
X["gender_enc"] = le_gender.fit_transform(feat["gender"].fillna("Unknown").astype(str))
X["country_enc"] = le_country.fit_transform(feat["country"].fillna("Unknown").astype(str))
X["acq_enc"] = le_acq.fit_transform(feat.get("acquisition_channel", pd.Series(["Unknown"]*len(feat))).fillna("Unknown").astype(str))
X["plan_enc"] = le_plan.fit_transform(feat["plan_name"].fillna("Standard").astype(str))
y = feat["churned"].astype(int)

Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
model = GradientBoostingClassifier(n_estimators=100, max_depth=5, random_state=42)
model.fit(Xtr, ytr)
print("Churn AUC", roc_auc_score(yte, model.predict_proba(Xte)[:,1]))
joblib.dump(model, MODELS / "churn_model.pkl")
joblib.dump({"gender": le_gender, "country": le_country, "acq": le_acq, "plan": le_plan, "feature_cols": feature_cols}, MODELS / "churn_encoders.pkl")
feat["churn_probability"] = model.predict_proba(X)[:, 1]
feat.to_csv(PROCESSED / "customer_features.csv", index=False)
print("Saved models to", MODELS)
