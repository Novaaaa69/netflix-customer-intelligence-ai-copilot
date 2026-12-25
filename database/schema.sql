-- ============================================================================
-- Netflix Customer Intelligence Platform
-- PostgreSQL Schema (MySQL-compatible with minor adjustments)
-- ============================================================================

-- Drop existing tables (safe re-run)
DROP TABLE IF EXISTS churn_labels CASCADE;
DROP TABLE IF EXISTS customer_feedback CASCADE;
DROP TABLE IF EXISTS support_tickets CASCADE;
DROP TABLE IF EXISTS payments CASCADE;
DROP TABLE IF EXISTS viewing_activity CASCADE;
DROP TABLE IF EXISTS subscriptions CASCADE;
DROP TABLE IF EXISTS content CASCADE;
DROP TABLE IF EXISTS customers CASCADE;
DROP TABLE IF EXISTS subscription_plans CASCADE;

-- ----------------------------------------------------------------------------
-- 1. subscription_plans
-- ----------------------------------------------------------------------------
CREATE TABLE subscription_plans (
    plan_id         INTEGER PRIMARY KEY,
    plan_name       VARCHAR(50) NOT NULL UNIQUE,
    monthly_price   NUMERIC(6,2) NOT NULL,
    max_screens     INTEGER NOT NULL,
    video_quality   VARCHAR(30) NOT NULL,
    ads_included    BOOLEAN NOT NULL DEFAULT FALSE,
    download_allowed BOOLEAN NOT NULL DEFAULT TRUE
);

-- ----------------------------------------------------------------------------
-- 2. customers
-- ----------------------------------------------------------------------------
CREATE TABLE customers (
    customer_id         INTEGER PRIMARY KEY,
    first_name          VARCHAR(100),
    last_name           VARCHAR(100),
    email               VARCHAR(255),
    age                 INTEGER,
    gender              VARCHAR(30),
    country             VARCHAR(100),
    city                VARCHAR(100),
    preferred_language  VARCHAR(50),
    acquisition_channel VARCHAR(50),
    registration_date   DATE,
    is_active           BOOLEAN DEFAULT TRUE
);

CREATE INDEX idx_customers_country ON customers(country);
CREATE INDEX idx_customers_reg_date ON customers(registration_date);
CREATE INDEX idx_customers_acq ON customers(acquisition_channel);

-- ----------------------------------------------------------------------------
-- 3. content
-- ----------------------------------------------------------------------------
CREATE TABLE content (
    content_id       INTEGER PRIMARY KEY,
    title            VARCHAR(255) NOT NULL,
    genre            VARCHAR(50),
    release_year     INTEGER,
    duration_minutes INTEGER,
    maturity_rating  VARCHAR(20),
    is_original      BOOLEAN DEFAULT FALSE,
    language         VARCHAR(50)
);

CREATE INDEX idx_content_genre ON content(genre);

-- ----------------------------------------------------------------------------
-- 4. subscriptions
-- ----------------------------------------------------------------------------
CREATE TABLE subscriptions (
    subscription_id INTEGER PRIMARY KEY,
    customer_id     INTEGER NOT NULL REFERENCES customers(customer_id),
    plan_id         INTEGER NOT NULL REFERENCES subscription_plans(plan_id),
    start_date      DATE NOT NULL,
    end_date        DATE,
    status          VARCHAR(20) NOT NULL,  -- Active / Cancelled
    auto_renew      BOOLEAN DEFAULT TRUE
);

CREATE INDEX idx_subs_customer ON subscriptions(customer_id);
CREATE INDEX idx_subs_plan ON subscriptions(plan_id);
CREATE INDEX idx_subs_status ON subscriptions(status);
CREATE INDEX idx_subs_dates ON subscriptions(start_date, end_date);

-- ----------------------------------------------------------------------------
-- 5. viewing_activity
-- ----------------------------------------------------------------------------
CREATE TABLE viewing_activity (
    viewing_id              INTEGER PRIMARY KEY,
    customer_id             INTEGER NOT NULL REFERENCES customers(customer_id),
    content_id              INTEGER NOT NULL REFERENCES content(content_id),
    session_start           TIMESTAMP,
    watch_duration_minutes  INTEGER,
    completion_percentage   NUMERIC(5,1),
    device_type             VARCHAR(50),
    session_duration_minutes INTEGER
);

CREATE INDEX idx_view_customer ON viewing_activity(customer_id);
CREATE INDEX idx_view_content ON viewing_activity(content_id);
CREATE INDEX idx_view_session ON viewing_activity(session_start);

-- ----------------------------------------------------------------------------
-- 6. payments
-- ----------------------------------------------------------------------------
CREATE TABLE payments (
    payment_id      INTEGER PRIMARY KEY,
    customer_id     INTEGER NOT NULL REFERENCES customers(customer_id),
    subscription_id INTEGER,  -- intentionally nullable (data quality issue)
    payment_date    DATE NOT NULL,
    amount          NUMERIC(8,2),
    status          VARCHAR(20) NOT NULL,  -- Success / Failed / Retry Success
    payment_method  VARCHAR(50)
);

CREATE INDEX idx_pay_customer ON payments(customer_id);
CREATE INDEX idx_pay_date ON payments(payment_date);
CREATE INDEX idx_pay_status ON payments(status);
CREATE INDEX idx_pay_sub ON payments(subscription_id);

-- ----------------------------------------------------------------------------
-- 7. support_tickets
-- ----------------------------------------------------------------------------
CREATE TABLE support_tickets (
    ticket_id                    INTEGER PRIMARY KEY,
    customer_id                  INTEGER NOT NULL REFERENCES customers(customer_id),
    ticket_date                  VARCHAR(50),  -- stored as text to preserve malformed values
    category                     VARCHAR(50),
    ticket_description           TEXT,
    status                       VARCHAR(30),
    customer_satisfaction_score  NUMERIC(3,1),
    resolved_at                  TIMESTAMP
);

CREATE INDEX idx_ticket_customer ON support_tickets(customer_id);
CREATE INDEX idx_ticket_category ON support_tickets(category);
CREATE INDEX idx_ticket_status ON support_tickets(status);

-- ----------------------------------------------------------------------------
-- 8. customer_feedback
-- ----------------------------------------------------------------------------
CREATE TABLE customer_feedback (
    feedback_id     INTEGER PRIMARY KEY,
    customer_id     INTEGER NOT NULL REFERENCES customers(customer_id),
    feedback_date   DATE,
    rating          INTEGER CHECK (rating BETWEEN 1 AND 5),
    feedback_text   TEXT,
    sentiment_label VARCHAR(20)
);

CREATE INDEX idx_fb_customer ON customer_feedback(customer_id);
CREATE INDEX idx_fb_sentiment ON customer_feedback(sentiment_label);

-- ----------------------------------------------------------------------------
-- 9. churn_labels
-- ----------------------------------------------------------------------------
CREATE TABLE churn_labels (
    customer_id INTEGER PRIMARY KEY REFERENCES customers(customer_id),
    churned     SMALLINT NOT NULL CHECK (churned IN (0, 1)),
    churn_date  DATE
);

CREATE INDEX idx_churn_flag ON churn_labels(churned);

-- ============================================================================
-- Helpful views for analytics
-- ============================================================================

CREATE OR REPLACE VIEW v_active_subscriptions AS
SELECT s.*, p.plan_name, p.monthly_price
FROM subscriptions s
JOIN subscription_plans p ON s.plan_id = p.plan_id
WHERE s.status = 'Active';

CREATE OR REPLACE VIEW v_customer_summary AS
SELECT
    c.customer_id,
    c.first_name,
    c.last_name,
    c.country,
    c.registration_date,
    cl.churned,
    cl.churn_date,
    COUNT(DISTINCT s.subscription_id) AS total_subscriptions,
    COUNT(DISTINCT v.viewing_id) AS total_sessions,
    COALESCE(SUM(CASE WHEN pay.status = 'Success' THEN pay.amount ELSE 0 END), 0) AS lifetime_revenue
FROM customers c
LEFT JOIN churn_labels cl ON c.customer_id = cl.customer_id
LEFT JOIN subscriptions s ON c.customer_id = s.customer_id
LEFT JOIN viewing_activity v ON c.customer_id = v.customer_id
LEFT JOIN payments pay ON c.customer_id = pay.customer_id
GROUP BY c.customer_id, c.first_name, c.last_name, c.country, c.registration_date, cl.churned, cl.churn_date;
