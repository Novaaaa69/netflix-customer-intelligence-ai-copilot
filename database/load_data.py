#!/usr/bin/env python3
"""
Load cleaned CSVs into the Netflix Intelligence PostgreSQL database.
Run after schema.sql has been applied and data has been cleaned.
"""

import os
from pathlib import Path
import pandas as pd
from sqlalchemy import create_engine, text

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parents[1] / ".env")
except ImportError:
    pass

# ---------------------------------------------------------------------------
# Configuration – override with environment variables if needed
# ---------------------------------------------------------------------------
DB_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:postgres@localhost:5432/netflix_intelligence"
)

PROCESSED_DIR = Path(__file__).resolve().parents[1] / "data" / "processed"
RAW_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"

# Prefer processed (cleaned) files; fall back to raw if not yet cleaned
DATA_DIR = PROCESSED_DIR if any(PROCESSED_DIR.glob("*.csv")) else RAW_DIR

TABLE_FILE_MAP = {
    "subscription_plans": "subscription_plans.csv",
    "customers": "customers.csv",
    "content": "content.csv",
    "subscriptions": "subscriptions.csv",
    "viewing_activity": "viewing_activity.csv",
    "payments": "payments.csv",
    "support_tickets": "support_tickets.csv",
    "customer_feedback": "customer_feedback.csv",
    "churn_labels": "churn_labels.csv",
}

# Load order respects foreign-key dependencies
LOAD_ORDER = [
    "subscription_plans",
    "customers",
    "content",
    "subscriptions",
    "viewing_activity",
    "payments",
    "support_tickets",
    "customer_feedback",
    "churn_labels",
]


def main():
    print(f"Connecting to: {DB_URL}")
    engine = create_engine(DB_URL)

    with engine.begin() as conn:
        # Disable FK checks temporarily for bulk load (PostgreSQL way)
        conn.execute(text("SET session_replication_role = 'replica';"))

        for table in LOAD_ORDER:
            fname = TABLE_FILE_MAP[table]
            fpath = DATA_DIR / fname
            if not fpath.exists():
                print(f"  ⚠  Skipping {table}: {fpath} not found")
                continue

            print(f"  Loading {table} from {fpath.name} ...", end=" ", flush=True)
            df = pd.read_csv(fpath)

            # Basic type fixes
            date_cols = [c for c in df.columns if "date" in c.lower() or c.endswith("_at")]
            for col in date_cols:
                if col in df.columns:
                    df[col] = pd.to_datetime(df[col], errors="coerce")

            int_cols = [
                c for c in ("age", "subscription_id", "release_year", "duration_minutes",
                            "watch_duration_minutes", "session_duration_minutes", "rating", "churned")
                if c in df.columns
            ]
            for col in int_cols:
                df[col] = pd.to_numeric(df[col], errors="coerce").round().astype("Int64")

            df.to_sql(table, conn, if_exists="append", index=False, method="multi", chunksize=5000)
            print(f"{len(df):,} rows")

        conn.execute(text("SET session_replication_role = 'origin';"))

    print("\n✅ Load complete.")
    print("Run a quick sanity check:")
    print("  psql -d netflix_intelligence -c 'SELECT COUNT(*) FROM customers;'")


if __name__ == "__main__":
    main()
