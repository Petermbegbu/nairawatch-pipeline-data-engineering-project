# NairaWatch FX Rate Pipeline

## Project Overview

NairaWatch is an automated data engineering pipeline that tracks USD, GBP, EUR, and CNY exchange rates against the Nigerian Naira (NGN). It collects 60 days of historical data and the latest exchange-rate snapshot, processes the data, and stores it in PostgreSQL for analysis.

## Technologies

- Python, Pandas
- PostgreSQL
- Apache Airflow
- Docker & Docker Compose
- SQLAlchemy
- Parquet

## Pipeline Architecture

The pipeline follows a Bronze–Silver–Gold architecture:

- **Bronze:** Extracts and stores raw API responses and exchange-rate data.
- **Silver:** Cleans, standardises, deduplicates, imputes missing historical dates, and flags suspicious rates.
- **Gold:** Generates currency summaries, including latest, best, worst, average rates, and volatility.
- **Load:** Loads the processed datasets into PostgreSQL.
Apache Airflow orchestrates the daily pipeline execution.

![Medallion Architecture](images/Architecture.png)

## Airflow Orchestration

![Airflow](images/Airflow_Orchestration.png)

## Database

The PostgreSQL database is `nairawatch_db`, with three schemas:

- `bronze.raw_rates`
- `silver.daily_rates`
- `gold.fx_summary`

## SQL Analysis

The `sql/analysis.sql` file answers five business questions:

1. How have currencies moved against NGN week by week?
2. What were the best and worst days to buy each currency?
3. How do today's rates compare with their 7-day moving averages?
4. Which days recorded daily exchange-rate movements greater than 2%?
5. Which currency was the most volatile?

## Setup and Execution

1. Clone the repository.
2. Create and activate a Python virtual environment.
3. Install dependencies using `pip install -r requirements.txt`.
4. Configure the required environment variables using `.env.example`.
5. Start the services using `docker compose up -d`.
6. Trigger the `nairawatch_pipeline` DAG in Airflow.

## Data Sources

- Historical rates: [fawazahmed0 Currency API](https://github.com/fawazahmed0/exchange-api).
- Latest rates: [ExchangeRate-API](https://www.exchangerate-api.com/).



## Data Quality Note

Missing historical rates are forward-filled and backward-filled where necessary. Imputed records are flagged and included in analytical calculations. Volatility results should therefore be interpreted with this treatment in mind.
