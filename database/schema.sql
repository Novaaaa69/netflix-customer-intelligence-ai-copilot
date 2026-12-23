-- Netflix Customer Intelligence Platform - PostgreSQL Schema
-- See full schema in project zip; this is the core DDL summary.
-- Full file is in the repository after complete push.

CREATE TABLE IF NOT EXISTS subscription_plans (
    plan_id INTEGER PRIMARY KEY,
    plan_name VARCHAR(50) NOT NULL UNIQUE,
    monthly_price NUMERIC(6,2) NOT NULL,
    max_screens INTEGER NOT NULL,
    video_quality VARCHAR(30) NOT NULL,
    ads_included BOOLEAN NOT NULL DEFAULT FALSE,
    download_allowed BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS customers (
    customer_id INTEGER PRIMARY KEY,
    first_name VARCHAR(100),
    last_name VARCHAR(100),
    email VARCHAR(255),
    age INTEGER,
    gender VARCHAR(30),
    country VARCHAR(100),
    city VARCHAR(100),
    preferred_language VARCHAR(50),
    acquisition_channel VARCHAR(50),
    registration_date DATE,
    is_active BOOLEAN DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS churn_labels (
    customer_id INTEGER PRIMARY KEY REFERENCES customers(customer_id),
    churned SMALLINT NOT NULL CHECK (churned IN (0, 1)),
    churn_date DATE
);

-- Full schema with viewing_activity, payments, support_tickets, etc.
-- is included in the local project / download zip.
