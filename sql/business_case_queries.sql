-- PhonePe Transaction Insights: business-focused SQL queries

-- 1. National yearly transaction growth
SELECT
    year,
    SUM(transaction_count) AS total_transactions,
    ROUND(SUM(transaction_amount), 2) AS total_amount
FROM aggregated_transaction
WHERE granularity = 'state'
GROUP BY year
ORDER BY year;

-- 2. Latest quarter category mix
WITH latest_period AS (
    SELECT MAX(year * 10 + quarter) AS period_key FROM aggregated_transaction WHERE granularity = 'state'
)
SELECT
    category,
    SUM(transaction_count) AS total_transactions,
    ROUND(SUM(transaction_amount), 2) AS total_amount
FROM aggregated_transaction
WHERE granularity = 'state'
  AND (year * 10 + quarter) = (SELECT period_key FROM latest_period)
GROUP BY category
ORDER BY total_amount DESC;

-- 3. Top states by latest transaction value
WITH latest_period AS (
    SELECT MAX(year * 10 + quarter) AS period_key FROM map_transaction WHERE entity_level = 'state'
)
SELECT
    entity_name AS state,
    SUM(transaction_count) AS total_transactions,
    ROUND(SUM(transaction_amount), 2) AS total_amount,
    ROUND(SUM(transaction_amount) / NULLIF(SUM(transaction_count), 0), 2) AS avg_ticket_size
FROM map_transaction
WHERE entity_level = 'state'
  AND (year * 10 + quarter) = (SELECT period_key FROM latest_period)
GROUP BY entity_name
ORDER BY total_amount DESC
LIMIT 10;

-- 4. Latest quarter user penetration by state
WITH latest_period AS (
    SELECT MAX(year * 10 + quarter) AS period_key FROM map_user WHERE entity_level = 'state'
)
SELECT
    entity_name AS state,
    SUM(registered_users) AS registered_users,
    SUM(app_opens) AS app_opens
FROM map_user
WHERE entity_level = 'state'
  AND (year * 10 + quarter) = (SELECT period_key FROM latest_period)
GROUP BY entity_name
ORDER BY registered_users DESC
LIMIT 10;

-- 5. Insurance momentum by year
SELECT
    year,
    SUM(transaction_count) AS insurance_transactions,
    ROUND(SUM(transaction_amount), 2) AS insurance_amount
FROM aggregated_insurance
WHERE granularity = 'state'
GROUP BY year
ORDER BY year;
