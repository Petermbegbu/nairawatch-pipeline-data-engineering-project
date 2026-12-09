-- Create the Bronze schema.
CREATE SCHEMA IF NOT EXISTS bronze;

-- Create the Silver schema.
CREATE SCHEMA IF NOT EXISTS silver;

-- Create the Gold schema.
CREATE SCHEMA IF NOT EXISTS gold;


-- BRONZE TABLE
-- Stores the raw exchange-rate records.
CREATE TABLE IF NOT EXISTS bronze.raw_rates (
    rate_date DATE,
    base_currency VARCHAR(4),
    target_currency VARCHAR(3),
    exchange_rate NUMERIC(10, 6),
    source VARCHAR(50),
    extracted_at TIMESTAMPTZ
);


-- SILVER TABLE
-- Stores cleaned and validated exchange-rate records.
CREATE TABLE IF NOT EXISTS silver.daily_rates (
    rate_date DATE,
    base_currency VARCHAR(3),
    target_currency VARCHAR(3),
    exchange_rate NUMERIC(10, 6),
    source VARCHAR(50),
    extracted_at TIMESTAMPTZ,
    is_imputed BOOLEAN,
    is_suspicious BOOLEAN,
    PRIMARY KEY (rate_date, base_currency, target_currency)
);


-- GOLD TABLE
-- Stores the summary for each currency.
CREATE TABLE IF NOT EXISTS gold.fx_summary (
    base_currency VARCHAR(3) PRIMARY KEY,
    target_currency VARCHAR(3),
    latest_rate NUMERIC(10, 3),
    best_rate NUMERIC(10, 3),
    best_rate_date DATE,
    worst_rate NUMERIC(10, 3),
    worst_rate_date DATE,
    average_rate NUMERIC(10, 3),
    volatility NUMERIC(10, 3)
);
