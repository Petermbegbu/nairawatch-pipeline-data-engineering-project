-- =====================================================
-- BUSINESS QUESTION 1:
-- How did each currency move against the naira,
-- week by week, over the last 60 days?
-- =====================================================

SELECT
    DATE_TRUNC('week', rate_date)::DATE AS week_start,   -- Select the beginning of each week.
    base_currency,                                       -- Identify the currency being analysed.
    target_currency,                                     -- Identify the target currency.
    ROUND(AVG(exchange_rate), 3) AS avg_weekly_rate,     -- Calculate the average exchange rate for each week.
    ROUND(MIN(exchange_rate), 3) AS lowest_weekly_rate,  -- Find the lowest exchange rate recorded during the week.
    ROUND(MAX(exchange_rate), 3) AS highest_weekly_rate, -- Find the highest exchange rate recorded during the week.
    COUNT(*) AS total_weekly_records                     -- To make sure we are calculating for 7 days
FROM silver.daily_rates                                  -- Read the cleaned exchange-rate data from Silver.
-- Restrict the analysis to the historical 60-day period. AND Exclude the latest API data from the historical analysis.
WHERE rate_date >= CURRENT_DATE - INTERVAL '60 days' AND source <> 'latest_api'
GROUP BY                           -- Group records by week and currency.
    DATE_TRUNC('week', rate_date)::DATE, base_currency, target_currency
ORDER BY                           -- Display the results chronologically for each currency.
    base_currency, week_start;





-- =====================================================
-- BUSINESS QUESTION 2:
-- Which day was best and worst to buy each currency?
-- =====================================================

-- Using CTE, First step - Create a temporary result containing historical exchange rates.
WITH historical_rates AS (
    SELECT                                             -- Select the historical exchange-rate records.
        rate_date,
        base_currency,
        target_currency,
        exchange_rate
    FROM silver.daily_rates                            -- Read the cleaned data from the Silver table.
    -- Filter the analysis to the last 60 days. AND Exclude the latest API snapshot.
    WHERE rate_date >= CURRENT_DATE - INTERVAL '60 days' AND source <> 'latest_api'
),
-- Second step - Calculate the lowest and highest rates for each currency.
currency_extremes AS (
    SELECT
        base_currency,
        target_currency,
        MIN(exchange_rate) AS best_rate,           -- Find the lowest exchange rate in the period.
        MAX(exchange_rate) AS worst_rate           -- Find the highest exchange rate in the period.
    FROM historical_rates                          -- Use the historical_rates created above.
    GROUP BY                                       -- Group records by currency.
        base_currency, target_currency
)
-- Third step - Return the best and worst rates with their corresponding dates.
SELECT
    CE.base_currency,                      -- Identify the currency.
    CE.target_currency,                    -- Identify the target currency.
    CE.best_rate,                          -- Display the lowest exchange rate.
    CE.worst_rate,                         -- Display the highest exchange rate.
    -- Find the earliest date on which the lowest rate occurred.
    MIN(HR.rate_date)         -- MIN() here gets earliest date if lowest rate occurred in 2 different dates
        FILTER (WHERE HR.exchange_rate = CE.best_rate) AS best_rate_date,
    -- Find the earliest date on which the highest rate occurred.
    MIN(HR.rate_date)         -- MIN() here gets earliest date if highest rate occurred in 2 different dates
        FILTER (WHERE HR.exchange_rate = CE.worst_rate) AS worst_rate_date
FROM currency_extremes AS CE
JOIN historical_rates AS HR   -- Join the HR to their calculated CE, Match records using their currency codes.
    ON CE.base_currency = HR.base_currency AND CE.target_currency = HR.target_currency
GROUP BY                      -- Group the results by currency and its extreme rates.
    CE.base_currency, CE.target_currency, CE.best_rate, CE.worst_rate
ORDER BY                      -- Display the results alphabetically by currency.
    CE.base_currency;




-- =====================================================
-- BUSINESS QUESTION 3:
-- What is the 7-day moving average for each currency,
-- and is the latest rate above or below it?
-- =====================================================

-- Using CTE, First step - Create a temporary result containing historical exchange rates.
WITH historical_rates AS (
    SELECT                              -- Select the required exchange-rate columns.
        rate_date,
        base_currency,
        target_currency,
        exchange_rate
    FROM silver.daily_rates             -- Read the exchange-rate data from silver.daily_rates.
    -- Restrict the analysis to the last 60 days, AND Exclude the latest API snapshot.
    WHERE rate_date >= CURRENT_DATE - INTERVAL '60 days' AND source <> 'latest_api'
),
-- Second step - Calculate the rolling 7-observation average for each currency.
moving_averages AS (
    SELECT                               -- Select the historical records.
        rate_date,
        base_currency,
        target_currency,
        exchange_rate,
        -- Calculate the average of the current and previous six observations.
        AVG(exchange_rate) OVER ( PARTITION BY base_currency ORDER BY rate_date
            ROWS BETWEEN 6 PRECEDING AND CURRENT ROW ) AS moving_avg_7_day
    FROM historical_rates                -- Use the historical exchange-rate records.
),
-- Third step - Identify the latest historical rate and its moving averages.
historical_moving_avgs AS (
    SELECT                               -- Select the record for each currency.
        rate_date,
        base_currency,
        target_currency,
        exchange_rate,
        moving_avg_7_day,
        -- Rank records from newest to oldest for each currency.
        ROW_NUMBER() OVER (PARTITION BY base_currency ORDER BY rate_date DESC) AS row_number
    FROM moving_averages                  -- Use the calculated moving averages.
),
-- Fourth step - Get today's latest api rates
today_rates AS (
    SELECT
        base_currency,
        target_currency,
        rate_date,
        exchange_rate
    FROM silver.daily_rates
    WHERE source = 'latest_api'
)
-- Fifth step - Compare today's API rate with its 7days moving average.
SELECT
    today.base_currency,
    today.target_currency,
    today.rate_date AS latest_rate_date,
    ROUND(today.exchange_rate, 3) AS latest_rate,
    ROUND(hma.moving_avg_7_day, 3) AS latest_moving_avg_7_day,
    CASE                        -- compare today rate with historical moving average rate
        WHEN today.exchange_rate > hma.moving_avg_7_day THEN 'Above moving average'
        WHEN today.exchange_rate < hma.moving_avg_7_day THEN 'Below moving average'
        ELSE 'Equal to moving average'
    END AS rate_position
FROM today_rates AS today                      -- read from today_rates above
JOIN historical_moving_avgs AS hma             -- Join with historical_moving_avgs using their currencies
    ON today.base_currency = hma.base_currency AND today.target_currency = hma.target_currency
WHERE hma.row_number = 1
ORDER BY today.base_currency;




-- =====================================================
-- BUSINESS QUESTION 4:
-- Which days had a daily exchange-rate movement greater than 2%,
-- and for which currencies?
-- =====================================================

-- Step 1: Retrieve historical exchange rates from silver.daily_rates.
WITH historical_rates AS (
    SELECT
        rate_date,
        base_currency,
        target_currency,
        exchange_rate
    FROM silver.daily_rates
    WHERE rate_date >= CURRENT_DATE - INTERVAL '60 days'
),
-- Step 2: Get the previous day's exchange rate for each currency.
daily_changes AS (
    SELECT
        rate_date,
        base_currency,
        target_currency,
        exchange_rate,
        -- Retrieve the previous observation for the same currency.
        LAG(exchange_rate) OVER (PARTITION BY base_currency ORDER BY rate_date) AS previous_rate
    FROM historical_rates
),
-- Step 3: Calculate the daily percentage movement.
percentage_changes AS (
    SELECT
        rate_date,
        base_currency,
        target_currency,
        exchange_rate,
        previous_rate,
        -- Calculate the percentage change from the previous observation.
        ((exchange_rate - previous_rate) / previous_rate) * 100 AS daily_pct_change
    FROM daily_changes
    WHERE previous_rate IS NOT NULL       -- Exclude the null rows
)
-- Step 4: Return only movements greater than 2% in either direction.
SELECT
    rate_date,
    base_currency,
    target_currency,
    ROUND(previous_rate, 3) AS previous_rate,
    ROUND(exchange_rate, 3) AS current_rate,
    ROUND(daily_pct_change, 3) AS daily_pct_change
FROM percentage_changes
WHERE ABS(daily_pct_change) > 2          -- Filter value where movement is larger than 2 (-2 0r +2)
ORDER BY rate_date, base_currency;



-- =====================================================
-- BUSINESS QUESTION 5:
-- Which currency has been the most volatile over the period?
-- =====================================================

-- Step 1: Retrieve historical exchange rates.
WITH historical_rates AS (
    SELECT
        rate_date,
        base_currency,
        target_currency,
        exchange_rate
    FROM silver.daily_rates
    WHERE rate_date >= CURRENT_DATE - INTERVAL '60 days' --AND source <> 'latest_api'
),
-- Step 2: Calculate the previous day's exchange rate.
daily_changes AS (
    SELECT
        rate_date,
        base_currency,
        target_currency,
        exchange_rate,
        LAG(exchange_rate) OVER (PARTITION BY base_currency ORDER BY rate_date) AS previous_rate
    FROM historical_rates
),
-- Step 3: Calculate daily percentage changes.
percentage_changes AS (
    SELECT
        rate_date,
        base_currency,
        target_currency,
        ((exchange_rate - previous_rate) / previous_rate) * 100 AS daily_pct_change
    FROM daily_changes
    WHERE previous_rate IS NOT NULL
),
-- Step 4: Calculate volatility using standard deviation.
currency_volatility AS (
    SELECT
        base_currency,
        target_currency,
        STDDEV_SAMP(daily_pct_change) AS volatility
    FROM percentage_changes
    GROUP BY base_currency, target_currency
)
-- Step 5: Rank currencies from most to least volatile.
SELECT
    base_currency,
    target_currency,
    ROUND(volatility, 4) AS volatility,
    RANK() OVER (ORDER BY volatility DESC) AS volatility_rank
FROM currency_volatility
ORDER BY volatility_rank;
