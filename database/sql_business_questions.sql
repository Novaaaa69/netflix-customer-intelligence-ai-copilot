-- ============================================================================
-- Netflix Customer Intelligence Platform
-- 37 SQL Business Questions (Tier A / B / C)
-- ============================================================================
-- Instructions:
-- 1. Load cleaned data into PostgreSQL using schema.sql
-- 2. Answer every question with a working SELECT statement
-- 3. Place your solution under each question (or in a separate solutions file)
-- ============================================================================

-- ############################################################################
-- TIER A — Intermediate (15 questions)
-- Focus: Joins, aggregation, GROUP BY, basic filtering
-- ############################################################################

-- A1. How many customers are registered in each country? (Show top 10 countries)
-- A2. What is the distribution of customers across subscription plans (Basic / Standard / Premium)?
-- A3. What is the average monthly revenue (successful payments) by plan?
-- A4. How many viewing sessions occurred per device type?
-- A5. What is the overall churn rate (percentage of customers with churned = 1)?
-- A6. List the top 10 most-watched content titles by total watch minutes.
-- A7. How many support tickets were created in each category?
-- A8. What is the average customer satisfaction score by ticket category (resolved tickets only)?
-- A9. How many customers were acquired through each acquisition channel?
-- A10. What is the total lifetime revenue (sum of successful payment amounts) generated so far?
-- A11. How many active vs cancelled subscriptions exist right now?
-- A12. What is the average age of customers by gender? (ignore null ages)
-- A13. How many feedback entries fall into each sentiment label (Positive / Neutral / Negative)?
-- A14. What is the average completion percentage across all viewing sessions? (ignore nulls)
-- A15. List the top 5 cities by number of registered customers.

-- ############################################################################
-- TIER B — Advanced (12 questions)
-- Focus: CTEs, window functions (RANK, LAG, LEAD, NTILE), cohort analysis
-- ############################################################################

-- B1. For each country, rank the top 3 acquisition channels by number of customers.
--     (Use RANK or DENSE_RANK)

-- B2. Calculate month-over-month growth in new customer registrations.
--     (Use LAG to compare current month vs previous month)

-- B3. Build a cohort retention table: for each registration month, what percentage
--     of customers were still active (had at least one viewing session) in the
--     subsequent 1, 2, and 3 months?

-- B4. Using NTILE(4), segment customers into quartiles based on total successful
--     payment amount (lifetime value). Show the average churn rate per quartile.

-- B5. For each customer, compute the number of days between their registration date
--     and their first viewing session. Report the average and median of this lag.

-- B6. Identify customers who changed plans at least once. For those customers,
--     show the sequence of plans they held (using string aggregation or array).

-- B7. Calculate a rolling 3-month average of monthly successful payment revenue.
--     (Use window frame ROWS BETWEEN 2 PRECEDING AND CURRENT ROW)

-- B8. Rank content titles within each genre by total watch minutes and return only
--     the #1 title per genre.

-- B9. Find the percentage of payments that failed, broken down by payment method.
--     Order by failure rate descending.

-- B10. For each month, compute the churn count and the cumulative churn count
--      from the beginning of the data to that month.

-- B11. Using a CTE, identify "power users" defined as customers in the top 10%
--      of total watch minutes. What is their average lifetime revenue compared
--      to the rest of the customer base?

-- B12. For support tickets that were resolved, calculate the average resolution
--      time in hours by category. Rank categories from slowest to fastest.

-- ############################################################################
-- TIER C — Expert (10 questions)
-- Focus: Multi-CTE pipelines combining engagement, billing, and support signals
-- ############################################################################

-- C1. Create a customer risk score that combines:
--     - days since last viewing activity (recency)
--     - number of failed payments
--     - average CSAT from support tickets
--     - number of support tickets
--     Normalize each component to 0-1 and produce a weighted composite score.
--     Return the top 50 highest-risk customers who have not yet churned.

-- C2. Build a plan-level profitability view:
--     For each plan, compute total revenue, total customers ever subscribed,
--     average tenure (days), churn rate, and revenue per customer.
--     Rank plans by revenue per customer.

-- C3. Month-over-month churn rate by country:
--     For the last 12 months of data, show for each country and month the
--     number of customers who churned that month and the churn rate relative
--     to active customers at the start of the month.

-- C4. Content affinity vs churn:
--     For each genre, calculate the average watch minutes of customers who
--     later churned vs those who did not. Identify genres where churned
--     customers watched significantly less (or more).

-- C5. Payment failure cascade:
--     Identify customers who had 2+ consecutive failed payments. Of those,
--     what percentage eventually churned, and what was their average time
--     (days) from the second failure to churn date?

-- C6. Support-driven churn analysis:
--     Among customers who filed at least one ticket in the "Payment Failure"
--     or "Billing" category, what is the churn rate compared to customers who
--     never filed such a ticket? Control for tenure by restricting both groups
--     to customers with at least 90 days of tenure.

-- C7. Engagement decay signal:
--     For each customer, compute the slope of monthly watch minutes over their
--     last 6 active months (or fewer if shorter tenure). Flag customers whose
--     slope is negative and steeper than the 25th percentile of all slopes.
--     What percentage of these "declining engagement" customers eventually churned?

-- C8. Multi-signal retention candidate list:
--     Produce a ranked list of currently active customers who satisfy ALL of:
--       a) Lifetime value (successful payments) in the top 40%
--       b) At least one failed payment in the last 90 days
--       c) Engagement (sessions in last 60 days) below their own historical average
--       d) Not already flagged as churned
--     Order by lifetime value descending. This is a high-value retention outreach list.

-- C9. Feedback sentiment trend:
--     For each calendar quarter, compute the percentage of feedback that is
--     Negative. Also compute the quarter-over-quarter change. Identify any
--     quarter where negative sentiment increased by more than 5 percentage points.

-- C10. End-to-end customer 360 snapshot (single query):
--      For a given customer_id (parameterize or pick a high-risk example), return
--      a single-row summary containing:
--        - demographics (country, age, registration date, acquisition channel)
--        - current plan and tenure days
--        - total lifetime revenue and number of failed payments
--        - total viewing sessions and average completion %
--        - number of support tickets and average CSAT
--        - latest feedback sentiment
--        - churn label and (if churned) days from registration to churn
--      This query powers the "Customer 360" card in the Streamlit app.

-- ============================================================================
-- END OF BUSINESS QUESTIONS
-- ============================================================================
-- Recommended approach:
-- 1. Solve Tier A completely before moving to Tier B.
-- 2. Use EXPLAIN ANALYZE on complex queries to verify index usage.
-- 3. Save all solutions in database/sql_solutions.sql for reproducibility.
-- ============================================================================
