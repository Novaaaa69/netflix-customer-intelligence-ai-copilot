-- ============================================================================
-- Netflix Customer Intelligence Platform
-- SQL Solutions for all 37 Business Questions
-- Run against the populated PostgreSQL database after cleaning + load
-- ============================================================================

-- ############################################################################
-- TIER A — Intermediate
-- ############################################################################

-- A1. Customers per country (top 10)
SELECT country, COUNT(*) AS customer_count
FROM customers
WHERE country IS NOT NULL AND country <> 'Unknown'
GROUP BY country
ORDER BY customer_count DESC
LIMIT 10;

-- A2. Plan distribution
SELECT p.plan_name, COUNT(DISTINCT s.customer_id) AS customers
FROM subscriptions s
JOIN subscription_plans p ON s.plan_id = p.plan_id
WHERE s.status = 'Active'
GROUP BY p.plan_name
ORDER BY customers DESC;

-- A3. Average monthly revenue by plan (successful payments)
SELECT p.plan_name,
       ROUND(AVG(pay.amount)::numeric, 2) AS avg_payment,
       ROUND(SUM(pay.amount)::numeric, 2) AS total_revenue
FROM payments pay
JOIN subscriptions s ON pay.subscription_id = s.subscription_id
JOIN subscription_plans p ON s.plan_id = p.plan_id
WHERE pay.status = 'Success'
GROUP BY p.plan_name
ORDER BY total_revenue DESC;

-- A4. Viewing sessions per device type
SELECT device_type, COUNT(*) AS sessions
FROM viewing_activity
GROUP BY device_type
ORDER BY sessions DESC;

-- A5. Overall churn rate
SELECT
    ROUND(100.0 * SUM(churned) / COUNT(*), 2) AS churn_rate_pct,
    SUM(churned) AS churned_customers,
    COUNT(*) AS total_customers
FROM churn_labels;

-- A6. Top 10 most-watched titles by total watch minutes
SELECT c.title, c.genre,
       SUM(v.watch_duration_minutes) AS total_watch_minutes,
       COUNT(*) AS sessions
FROM viewing_activity v
JOIN content c ON v.content_id = c.content_id
GROUP BY c.title, c.genre
ORDER BY total_watch_minutes DESC
LIMIT 10;

-- A7. Support tickets by category
SELECT category, COUNT(*) AS ticket_count
FROM support_tickets
GROUP BY category
ORDER BY ticket_count DESC;

-- A8. Average CSAT by ticket category (resolved only)
SELECT category,
       ROUND(AVG(customer_satisfaction_score)::numeric, 2) AS avg_csat,
       COUNT(*) AS resolved_tickets
FROM support_tickets
WHERE status IN ('Resolved', 'Closed')
  AND customer_satisfaction_score IS NOT NULL
GROUP BY category
ORDER BY avg_csat ASC;

-- A9. Customers by acquisition channel
SELECT acquisition_channel, COUNT(*) AS customers
FROM customers
GROUP BY acquisition_channel
ORDER BY customers DESC;

-- A10. Total lifetime revenue
SELECT ROUND(SUM(amount)::numeric, 2) AS total_lifetime_revenue
FROM payments
WHERE status = 'Success';

-- A11. Active vs cancelled subscriptions
SELECT status, COUNT(*) AS subscription_count
FROM subscriptions
GROUP BY status;

-- A12. Average age by gender
SELECT gender, ROUND(AVG(age)::numeric, 1) AS avg_age, COUNT(*) AS n
FROM customers
WHERE age IS NOT NULL
GROUP BY gender
ORDER BY avg_age DESC;

-- A13. Feedback sentiment distribution
SELECT sentiment_label, COUNT(*) AS feedback_count,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct
FROM customer_feedback
GROUP BY sentiment_label
ORDER BY feedback_count DESC;

-- A14. Average completion percentage
SELECT ROUND(AVG(completion_percentage)::numeric, 1) AS avg_completion_pct
FROM viewing_activity
WHERE completion_percentage IS NOT NULL;

-- A15. Top 5 cities by customers
SELECT city, country, COUNT(*) AS customers
FROM customers
WHERE city IS NOT NULL AND city <> 'Unknown'
GROUP BY city, country
ORDER BY customers DESC
LIMIT 5;

-- ############################################################################
-- TIER B — Advanced
-- ############################################################################

-- B1. Top 3 acquisition channels per country
WITH ranked AS (
    SELECT country, acquisition_channel, COUNT(*) AS n,
           RANK() OVER (PARTITION BY country ORDER BY COUNT(*) DESC) AS rnk
    FROM customers
    WHERE country IS NOT NULL AND country <> 'Unknown'
    GROUP BY country, acquisition_channel
)
SELECT country, acquisition_channel, n
FROM ranked
WHERE rnk <= 3
ORDER BY country, rnk;

-- B2. Month-over-month registration growth
WITH monthly AS (
    SELECT DATE_TRUNC('month', registration_date) AS month,
           COUNT(*) AS new_customers
    FROM customers
    WHERE registration_date IS NOT NULL
    GROUP BY 1
)
SELECT month, new_customers,
       LAG(new_customers) OVER (ORDER BY month) AS prev_month,
       ROUND(100.0 * (new_customers - LAG(new_customers) OVER (ORDER BY month))
             / NULLIF(LAG(new_customers) OVER (ORDER BY month), 0), 1) AS mom_growth_pct
FROM monthly
ORDER BY month;

-- B3. Cohort retention (simplified 1/2/3 month)
WITH cohorts AS (
    SELECT customer_id,
           DATE_TRUNC('month', registration_date) AS cohort_month
    FROM customers
    WHERE registration_date IS NOT NULL
),
activity AS (
    SELECT DISTINCT customer_id,
           DATE_TRUNC('month', session_start) AS activity_month
    FROM viewing_activity
    WHERE session_start IS NOT NULL
)
SELECT c.cohort_month,
       COUNT(DISTINCT c.customer_id) AS cohort_size,
       COUNT(DISTINCT CASE WHEN a.activity_month = c.cohort_month + INTERVAL '1 month'
                           THEN c.customer_id END) AS m1_retained,
       COUNT(DISTINCT CASE WHEN a.activity_month = c.cohort_month + INTERVAL '2 month'
                           THEN c.customer_id END) AS m2_retained,
       COUNT(DISTINCT CASE WHEN a.activity_month = c.cohort_month + INTERVAL '3 month'
                           THEN c.customer_id END) AS m3_retained
FROM cohorts c
LEFT JOIN activity a ON c.customer_id = a.customer_id
GROUP BY c.cohort_month
ORDER BY c.cohort_month;

-- B4. LTV quartiles vs churn rate
WITH ltv AS (
    SELECT customer_id, SUM(amount) AS lifetime_value
    FROM payments WHERE status = 'Success'
    GROUP BY customer_id
),
quartiles AS (
    SELECT customer_id, lifetime_value,
           NTILE(4) OVER (ORDER BY lifetime_value) AS ltv_quartile
    FROM ltv
)
SELECT q.ltv_quartile,
       ROUND(AVG(q.lifetime_value)::numeric, 2) AS avg_ltv,
       ROUND(AVG(cl.churned)::numeric, 3) AS churn_rate,
       COUNT(*) AS customers
FROM quartiles q
JOIN churn_labels cl ON q.customer_id = cl.customer_id
GROUP BY q.ltv_quartile
ORDER BY q.ltv_quartile;

-- B5. Days from registration to first viewing session
WITH first_view AS (
    SELECT customer_id, MIN(session_start) AS first_session
    FROM viewing_activity
    WHERE session_start IS NOT NULL
    GROUP BY customer_id
)
SELECT
    ROUND(AVG(EXTRACT(EPOCH FROM (fv.first_session - c.registration_date)) / 86400)::numeric, 1) AS avg_days_to_first_view,
    PERCENTILE_CONT(0.5) WITHIN GROUP (
        ORDER BY EXTRACT(EPOCH FROM (fv.first_session - c.registration_date)) / 86400
    ) AS median_days_to_first_view
FROM customers c
JOIN first_view fv ON c.customer_id = fv.customer_id
WHERE c.registration_date IS NOT NULL;

-- B6. Customers who changed plans (plan sequence)
WITH plan_seq AS (
    SELECT s.customer_id,
           STRING_AGG(p.plan_name, ' → ' ORDER BY s.start_date) AS plan_path,
           COUNT(*) AS n_plans
    FROM subscriptions s
    JOIN subscription_plans p ON s.plan_id = p.plan_id
    GROUP BY s.customer_id
    HAVING COUNT(*) > 1
)
SELECT * FROM plan_seq
ORDER BY n_plans DESC
LIMIT 20;

-- B7. Rolling 3-month average of successful payment revenue
WITH monthly_rev AS (
    SELECT DATE_TRUNC('month', payment_date) AS month,
           SUM(amount) AS revenue
    FROM payments
    WHERE status = 'Success'
    GROUP BY 1
)
SELECT month, revenue,
       ROUND(AVG(revenue) OVER (
           ORDER BY month
           ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
       )::numeric, 2) AS rolling_3m_avg
FROM monthly_rev
ORDER BY month;

-- B8. #1 title per genre by watch minutes
WITH ranked AS (
    SELECT c.genre, c.title,
           SUM(v.watch_duration_minutes) AS total_minutes,
           RANK() OVER (PARTITION BY c.genre ORDER BY SUM(v.watch_duration_minutes) DESC) AS rnk
    FROM viewing_activity v
    JOIN content c ON v.content_id = c.content_id
    GROUP BY c.genre, c.title
)
SELECT genre, title, total_minutes
FROM ranked
WHERE rnk = 1
ORDER BY total_minutes DESC;

-- B9. Payment failure rate by method
SELECT payment_method,
       COUNT(*) AS total_payments,
       SUM(CASE WHEN status = 'Failed' THEN 1 ELSE 0 END) AS failed,
       ROUND(100.0 * SUM(CASE WHEN status = 'Failed' THEN 1 ELSE 0 END) / COUNT(*), 2) AS failure_rate_pct
FROM payments
GROUP BY payment_method
ORDER BY failure_rate_pct DESC;

-- B10. Monthly churn count + cumulative
WITH monthly_churn AS (
    SELECT DATE_TRUNC('month', churn_date) AS month,
           COUNT(*) AS churn_count
    FROM churn_labels
    WHERE churned = 1 AND churn_date IS NOT NULL
    GROUP BY 1
)
SELECT month, churn_count,
       SUM(churn_count) OVER (ORDER BY month) AS cumulative_churn
FROM monthly_churn
ORDER BY month;

-- B11. Power users (top 10% watch minutes) vs rest — avg LTV
WITH watch AS (
    SELECT customer_id, SUM(watch_duration_minutes) AS total_minutes
    FROM viewing_activity
    GROUP BY customer_id
),
ranked AS (
    SELECT customer_id, total_minutes,
           PERCENT_RANK() OVER (ORDER BY total_minutes) AS pct_rank
    FROM watch
),
ltv AS (
    SELECT customer_id, SUM(amount) AS lifetime_value
    FROM payments WHERE status = 'Success'
    GROUP BY customer_id
)
SELECT
    CASE WHEN r.pct_rank >= 0.9 THEN 'Power User (top 10%)' ELSE 'Rest' END AS segment,
    COUNT(*) AS customers,
    ROUND(AVG(l.lifetime_value)::numeric, 2) AS avg_ltv
FROM ranked r
LEFT JOIN ltv l ON r.customer_id = l.customer_id
GROUP BY 1;

-- B12. Average resolution time (hours) by category
SELECT category,
       ROUND(AVG(EXTRACT(EPOCH FROM (resolved_at - ticket_date::timestamp)) / 3600)::numeric, 1) AS avg_resolution_hours,
       COUNT(*) AS tickets
FROM support_tickets
WHERE status IN ('Resolved', 'Closed')
  AND resolved_at IS NOT NULL
  AND ticket_date IS NOT NULL
GROUP BY category
ORDER BY avg_resolution_hours DESC;

-- ############################################################################
-- TIER C — Expert
-- ############################################################################

-- C1. Multi-signal risk score — top 50 non-churned high-risk customers
WITH signals AS (
    SELECT c.customer_id,
           COALESCE(EXTRACT(DAY FROM (DATE '2025-11-30' - MAX(v.session_start))), 999) AS days_since_last,
           COALESCE(SUM(CASE WHEN pay.status = 'Failed' THEN 1 ELSE 0 END), 0) AS failed_payments,
           COALESCE(AVG(t.customer_satisfaction_score), 3.5) AS avg_csat,
           COALESCE(COUNT(DISTINCT t.ticket_id), 0) AS ticket_count
    FROM customers c
    LEFT JOIN viewing_activity v ON c.customer_id = v.customer_id
    LEFT JOIN payments pay ON c.customer_id = pay.customer_id
    LEFT JOIN support_tickets t ON c.customer_id = t.customer_id
    GROUP BY c.customer_id
),
scored AS (
    SELECT s.*,
           (LEAST(s.days_since_last, 365)::float / 365) * 0.30
         + (LEAST(s.failed_payments, 5)::float / 5) * 0.30
         + ((5 - s.avg_csat) / 5) * 0.20
         + (LEAST(s.ticket_count, 5)::float / 5) * 0.20 AS risk_score
    FROM signals s
)
SELECT sc.customer_id, sc.risk_score, sc.days_since_last, sc.failed_payments,
       sc.avg_csat, sc.ticket_count
FROM scored sc
JOIN churn_labels cl ON sc.customer_id = cl.customer_id
WHERE cl.churned = 0
ORDER BY sc.risk_score DESC
LIMIT 50;

-- C2. Plan-level profitability (aggregate payments per subscription first to avoid fan-out)
WITH sub_rev AS (
    SELECT subscription_id,
           SUM(CASE WHEN status = 'Success' THEN amount ELSE 0 END) AS sub_revenue
    FROM payments
    WHERE subscription_id IS NOT NULL
    GROUP BY subscription_id
)
SELECT p.plan_name,
       COUNT(DISTINCT s.customer_id) AS total_customers,
       ROUND(COALESCE(SUM(sr.sub_revenue), 0)::numeric, 2) AS total_revenue,
       ROUND(AVG((COALESCE(s.end_date, DATE '2025-11-30') - s.start_date))::numeric, 0) AS avg_tenure_days,
       ROUND(AVG(cl.churned)::numeric, 3) AS churn_rate,
       ROUND((COALESCE(SUM(sr.sub_revenue), 0)
             / NULLIF(COUNT(DISTINCT s.customer_id), 0))::numeric, 2) AS revenue_per_customer
FROM subscription_plans p
JOIN subscriptions s ON p.plan_id = s.plan_id
LEFT JOIN sub_rev sr ON s.subscription_id = sr.subscription_id
LEFT JOIN churn_labels cl ON s.customer_id = cl.customer_id
GROUP BY p.plan_name
ORDER BY revenue_per_customer DESC;

-- C3. MoM churn rate by country (last 12 months)
WITH bounds AS (
    SELECT (DATE_TRUNC('month', MAX(churn_date)) - INTERVAL '11 months')::date AS start_month,
           DATE_TRUNC('month', MAX(churn_date))::date AS end_month
    FROM churn_labels
    WHERE churn_date IS NOT NULL
),
months AS (
    SELECT GENERATE_SERIES(b.start_month, b.end_month, INTERVAL '1 month')::date AS month
    FROM bounds b
),
countries AS (
    SELECT DISTINCT country
    FROM customers
    WHERE country IS NOT NULL AND country <> 'Unknown'
),
active_base AS (
    SELECT co.country, m.month,
           COUNT(DISTINCT c.customer_id) AS active_start
    FROM countries co
    CROSS JOIN months m
    JOIN customers c ON c.country = co.country AND c.registration_date < m.month
    LEFT JOIN churn_labels cl ON cl.customer_id = c.customer_id
    WHERE cl.churn_date IS NULL OR cl.churn_date >= m.month
    GROUP BY co.country, m.month
),
monthly_churn AS (
    SELECT c.country,
           DATE_TRUNC('month', cl.churn_date)::date AS month,
           COUNT(*) AS churned
    FROM churn_labels cl
    JOIN customers c ON cl.customer_id = c.customer_id
    WHERE cl.churned = 1 AND cl.churn_date IS NOT NULL
      AND c.country IS NOT NULL AND c.country <> 'Unknown'
    GROUP BY 1, 2
)
SELECT a.country, a.month,
       COALESCE(mc.churned, 0) AS churned,
       a.active_start,
       ROUND(100.0 * COALESCE(mc.churned, 0) / NULLIF(a.active_start, 0), 2) AS churn_rate_pct
FROM active_base a
LEFT JOIN monthly_churn mc ON mc.country = a.country AND mc.month = a.month
ORDER BY a.country, a.month;

-- C4. Genre affinity: watch minutes of churned vs retained
SELECT c.genre,
       ROUND(AVG(CASE WHEN cl.churned = 1 THEN v.watch_duration_minutes END)::numeric, 1) AS avg_watch_churned,
       ROUND(AVG(CASE WHEN cl.churned = 0 THEN v.watch_duration_minutes END)::numeric, 1) AS avg_watch_retained
FROM viewing_activity v
JOIN content c ON v.content_id = c.content_id
JOIN churn_labels cl ON v.customer_id = cl.customer_id
GROUP BY c.genre
ORDER BY avg_watch_churned ASC;

-- C5. Payment failure cascade → churn
WITH fails AS (
    SELECT customer_id, payment_date,
           ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY payment_date) AS fail_n
    FROM payments
    WHERE status = 'Failed'
),
second_fail AS (
    SELECT customer_id, payment_date AS second_fail_date
    FROM fails WHERE fail_n = 2
)
SELECT
    COUNT(*) AS customers_with_2plus_fails,
    SUM(cl.churned) AS eventually_churned,
    ROUND(100.0 * SUM(cl.churned) / COUNT(*), 1) AS churn_pct,
    ROUND(AVG(CASE WHEN cl.churned = 1
                   THEN (cl.churn_date - sf.second_fail_date) END)::numeric, 0) AS avg_days_fail_to_churn
FROM second_fail sf
JOIN churn_labels cl ON sf.customer_id = cl.customer_id;

-- C6. Support-driven churn (Payment Failure / Billing tickets)
WITH has_billing_ticket AS (
    SELECT DISTINCT customer_id
    FROM support_tickets
    WHERE category IN ('Payment Failure', 'Billing')
),
tenured AS (
    SELECT c.customer_id,
           CASE WHEN h.customer_id IS NOT NULL THEN 1 ELSE 0 END AS has_billing_tix,
           cl.churned
    FROM customers c
    JOIN churn_labels cl ON c.customer_id = cl.customer_id
    LEFT JOIN has_billing_ticket h ON c.customer_id = h.customer_id
    WHERE (DATE '2025-11-30' - c.registration_date) >= 90
)
SELECT has_billing_tix,
       COUNT(*) AS customers,
       ROUND(AVG(churned)::numeric, 3) AS churn_rate
FROM tenured
GROUP BY has_billing_tix;

-- C7. Engagement decay (simplified: recent vs prior watch)
WITH recent AS (
    SELECT customer_id, SUM(watch_duration_minutes) AS recent_mins
    FROM viewing_activity
    WHERE session_start >= DATE '2025-11-30' - INTERVAL '90 days'
    GROUP BY customer_id
),
prior AS (
    SELECT customer_id, SUM(watch_duration_minutes) AS prior_mins
    FROM viewing_activity
    WHERE session_start >= DATE '2025-11-30' - INTERVAL '180 days'
      AND session_start <  DATE '2025-11-30' - INTERVAL '90 days'
    GROUP BY customer_id
),
decay AS (
    SELECT COALESCE(r.customer_id, p.customer_id) AS customer_id,
           COALESCE(r.recent_mins, 0) - COALESCE(p.prior_mins, 0) AS watch_slope
    FROM recent r
    FULL OUTER JOIN prior p ON r.customer_id = p.customer_id
)
SELECT
    COUNT(*) AS declining_customers,
    ROUND(AVG(cl.churned)::numeric, 3) AS churn_rate_among_declining
FROM decay d
JOIN churn_labels cl ON d.customer_id = cl.customer_id
WHERE d.watch_slope < 0;

-- C8. High-value retention outreach list
WITH ltv AS (
    SELECT customer_id, SUM(amount) AS lifetime_value
    FROM payments WHERE status = 'Success'
    GROUP BY customer_id
),
ltv_cut AS (
    SELECT PERCENTILE_CONT(0.6) WITHIN GROUP (ORDER BY lifetime_value) AS p60
    FROM ltv
),
recent_fail AS (
    SELECT DISTINCT customer_id
    FROM payments
    WHERE status = 'Failed'
      AND payment_date >= DATE '2025-11-30' - INTERVAL '90 days'
),
recent_sessions AS (
    SELECT customer_id, COUNT(*) AS recent_sess
    FROM viewing_activity
    WHERE session_start >= DATE '2025-11-30' - INTERVAL '60 days'
    GROUP BY customer_id
),
hist_sessions AS (
    SELECT customer_id, COUNT(*)::float / GREATEST(
        EXTRACT(DAY FROM (DATE '2025-11-30' - MIN(session_start))) / 30.0, 1
    ) AS avg_monthly_sess
    FROM viewing_activity
    GROUP BY customer_id
)
SELECT l.customer_id, l.lifetime_value, rs.recent_sess
FROM ltv l
CROSS JOIN ltv_cut lc
JOIN recent_fail rf ON l.customer_id = rf.customer_id
JOIN recent_sessions rs ON l.customer_id = rs.customer_id
JOIN hist_sessions hs ON l.customer_id = hs.customer_id
JOIN churn_labels cl ON l.customer_id = cl.customer_id
WHERE l.lifetime_value >= lc.p60
  AND rs.recent_sess < hs.avg_monthly_sess * 2   -- below historical pace
  AND cl.churned = 0
ORDER BY l.lifetime_value DESC
LIMIT 50;

-- C9. Quarterly negative sentiment trend
WITH quarterly AS (
    SELECT DATE_TRUNC('quarter', feedback_date) AS quarter,
           COUNT(*) AS total_fb,
           SUM(CASE WHEN sentiment_label = 'Negative' THEN 1 ELSE 0 END) AS neg_fb
    FROM customer_feedback
    WHERE feedback_date IS NOT NULL
    GROUP BY 1
)
SELECT quarter,
       ROUND(100.0 * neg_fb / total_fb, 1) AS neg_pct,
       ROUND(100.0 * neg_fb / total_fb
           - LAG(100.0 * neg_fb / total_fb) OVER (ORDER BY quarter), 1) AS qoq_change_pp
FROM quarterly
ORDER BY quarter;

-- C10. Customer 360 snapshot (example: pick a high-risk customer)
-- Replace 10001 with any customer_id of interest
WITH params AS (SELECT 10001 AS cid)
SELECT
    c.customer_id, c.first_name, c.last_name, c.country, c.age,
    c.registration_date, c.acquisition_channel,
    p.plan_name AS current_plan,
    (DATE '2025-11-30' - c.registration_date) AS tenure_days,
    COALESCE(ltv.lifetime_value, 0) AS lifetime_revenue,
    COALESCE(fails.failed_payments, 0) AS failed_payments,
    COALESCE(views.total_sessions, 0) AS total_sessions,
    ROUND(views.avg_completion::numeric, 1) AS avg_completion_pct,
    COALESCE(tix.ticket_count, 0) AS support_tickets,
    ROUND(tix.avg_csat::numeric, 1) AS avg_csat,
    fb.sentiment_label AS latest_feedback_sentiment,
    cl.churned,
    cl.churn_date,
    CASE WHEN cl.churned = 1
         THEN (cl.churn_date - c.registration_date) END AS days_to_churn
FROM params
JOIN customers c ON c.customer_id = params.cid
LEFT JOIN LATERAL (
    SELECT sp.plan_name
    FROM subscriptions s
    JOIN subscription_plans sp ON s.plan_id = sp.plan_id
    WHERE s.customer_id = c.customer_id
    ORDER BY s.start_date DESC LIMIT 1
) p ON TRUE
LEFT JOIN (
    SELECT customer_id, SUM(amount) AS lifetime_value
    FROM payments WHERE status = 'Success' GROUP BY customer_id
) ltv ON ltv.customer_id = c.customer_id
LEFT JOIN (
    SELECT customer_id, COUNT(*) AS failed_payments
    FROM payments WHERE status = 'Failed' GROUP BY customer_id
) fails ON fails.customer_id = c.customer_id
LEFT JOIN (
    SELECT customer_id, COUNT(*) AS total_sessions, AVG(completion_percentage) AS avg_completion
    FROM viewing_activity GROUP BY customer_id
) views ON views.customer_id = c.customer_id
LEFT JOIN (
    SELECT customer_id, COUNT(*) AS ticket_count, AVG(customer_satisfaction_score) AS avg_csat
    FROM support_tickets GROUP BY customer_id
) tix ON tix.customer_id = c.customer_id
LEFT JOIN LATERAL (
    SELECT sentiment_label FROM customer_feedback
    WHERE customer_id = c.customer_id
    ORDER BY feedback_date DESC LIMIT 1
) fb ON TRUE
LEFT JOIN churn_labels cl ON cl.customer_id = c.customer_id;
