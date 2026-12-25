# Dataset Dictionary  
**Netflix Customer Intelligence Platform**

All nine files are located in `data/raw/`.  
They contain intentional data-quality issues that must be cleaned before modeling.

---

## 1. subscription_plans.csv

| Column | Type | Description | Notes |
|--------|------|-------------|-------|
| plan_id | int | Primary key | 1=Basic, 2=Standard, 3=Premium |
| plan_name | str | Plan display name | |
| monthly_price | float | USD price per month | 6.99 / 15.49 / 22.99 |
| max_screens | int | Concurrent streams allowed | |
| video_quality | str | Max resolution | SD / HD / UHD + HDR |
| ads_included | bool | Whether ads are shown | |
| download_allowed | bool | Offline downloads permitted | |

---

## 2. customers.csv (~8,168 rows including intentional duplicates)

| Column | Type | Description | Data-Quality Issues |
|--------|------|-------------|---------------------|
| customer_id | int | Primary key | ~120 exact-ID duplicates |
| first_name | str | | |
| last_name | str | | |
| email | str | | Slight variations on duplicates |
| age | int / null | | ~8% missing; extreme outliers (0, −5, 110–200) |
| gender | str | Male / Female / Other / Prefer not to say | |
| country | str / null | | ~5% missing; ~12% inconsistent spellings (USA, UK, Deutschland…) |
| city | str / null | | ~6% missing |
| preferred_language | str / null | | ~4% missing |
| acquisition_channel | str | Organic Search, Paid Social, etc. | |
| registration_date | date | | |
| is_active | bool | | Not authoritative — use churn_labels |

---

## 3. content.csv (500 titles)

| Column | Type | Description |
|--------|------|-------------|
| content_id | int | PK |
| title | str | |
| genre | str | Drama, Comedy, Action… |
| release_year | int | 1995–2025 |
| duration_minutes | int | |
| maturity_rating | str | G, PG, PG-13, R, TV-MA, TV-14 |
| is_original | bool | Netflix original flag |
| language | str | |

---

## 4. subscriptions.csv (~9,500 rows)

| Column | Type | Description |
|--------|------|-------------|
| subscription_id | int | PK |
| customer_id | int | FK → customers |
| plan_id | int | FK → subscription_plans |
| start_date | date | |
| end_date | date / null | null = still active |
| status | str | Active / Cancelled |
| auto_renew | bool | |

A customer may have multiple rows (plan changes).

---

## 5. viewing_activity.csv (~630k sessions)

| Column | Type | Description | Data-Quality Issues |
|--------|------|-------------|---------------------|
| viewing_id | int | PK | |
| customer_id | int | FK | |
| content_id | int | FK | |
| session_start | timestamp | | |
| watch_duration_minutes | int | | Extreme outliers (400–900 min) |
| completion_percentage | float / null | 0–100 | ~4% missing |
| device_type | str / null | | ~3% missing; inconsistent spellings (SmartTV, iPhone, Fire Stick…) |
| session_duration_minutes | int | | Outliers present |

---

## 6. payments.csv (~200k transactions)

| Column | Type | Description | Data-Quality Issues |
|--------|------|-------------|---------------------|
| payment_id | int | PK | |
| customer_id | int | FK | |
| subscription_id | int / null | FK (soft) | ~18% intentionally blank — must be reconciled |
| payment_date | date | | |
| amount | float | | Extreme outliers (0.01, 500, etc.) |
| status | str | Success / Failed / Retry Success | |
| payment_method | str | Credit Card, Debit Card, PayPal… | |

---

## 7. support_tickets.csv (~7,400 tickets)

| Column | Type | Description | Data-Quality Issues |
|--------|------|-------------|---------------------|
| ticket_id | int | PK | |
| customer_id | int | FK | |
| ticket_date | str | | ~1.5% malformed (32/13/2024, not_a_date…) |
| category | str | Billing, Streaming Quality, Payment Failure… | |
| ticket_description | text | Free-text complaint | Used for RAG |
| status | str | Open / In Progress / Resolved / Closed | |
| customer_satisfaction_score | float / null | 1–5 | Only present for Resolved/Closed |
| resolved_at | timestamp / null | | |

---

## 8. customer_feedback.csv (~5,500 entries)

| Column | Type | Description |
|--------|------|-------------|
| feedback_id | int | PK |
| customer_id | int | FK |
| feedback_date | date | |
| rating | int | 1–5 |
| feedback_text | text | Used for RAG |
| sentiment_label | str | Positive / Neutral / Negative |

---

## 9. churn_labels.csv (8,048 rows — one per unique customer)

| Column | Type | Description |
|--------|------|-------------|
| customer_id | int | PK / FK |
| churned | 0/1 | Ground-truth label |
| churn_date | date / null | Present only when churned = 1 |

**Churn drivers (noisy):** low engagement, payment failures, high ticket volume / low CSAT, short tenure, Basic plan.

---

## Recommended Cleaning Order

1. Standardize `country` and `device_type` to canonical values.  
2. Resolve duplicate `customer_id`s (keep earliest registration or richest record).  
3. Impute or drop missing `age`, `country`, `city`, `preferred_language`.  
4. Cap or remove extreme outliers in `age`, `watch_duration_minutes`, `amount`.  
5. Parse / fix malformed `ticket_date` values.  
6. Reconcile blank `payments.subscription_id` by matching `payment_date` to the customer’s active subscription window.
