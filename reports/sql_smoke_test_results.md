# SQL Smoke Test Results (DuckDB)

Generated: 2026-12-21T11:41:06.809464

PostgreSQL is not available in this environment; queries were validated on DuckDB using the same cleaned CSVs and schema-compatible SQL.

## A5_churn_rate
Status: **OK**

Rows returned: 1

```
 churn_rate_pct  churned_customers  total_customers
          38.73             3117.0             8048
```

## A2_plan_distribution
Status: **OK**

Rows returned: 3

```
plan_name  customers
 Standard       2499
    Basic       2205
  Premium       1632
```

## A7_tickets_by_category
Status: **OK**

Rows returned: 8

```
         category  ticket_count
          Billing          1308
Streaming Quality          1177
  Payment Failure          1058
   Account Access          1015
     Cancellation           877
```

## A10_total_revenue
Status: **OK**

Rows returned: 1

```
 total_lifetime_revenue
             2684041.84
```

## B9_failure_rate_by_method
Status: **OK**

Rows returned: 5

```
payment_method  total_payments  failed  failure_rate_pct
     Gift Card           40281  2379.0              5.91
Mobile Payment           40643  2400.0              5.91
        PayPal           40621  2366.0              5.82
   Credit Card           40560  2313.0              5.70
    Debit Card           40126  2266.0              5.65
```

## C2_plan_profitability
Status: **OK**

Rows returned: 3

```
plan_name  total_customers  total_revenue  churn_rate
 Standard             3652      922048.70       0.332
  Premium             2371      903171.91       0.312
    Basic             3238      375425.73       0.390
```

