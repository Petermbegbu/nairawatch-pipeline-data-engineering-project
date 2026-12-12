
import os
import logging
import sqlparse
import pandas as pd
from pathlib import Path
from datetime import datetime
from sqlalchemy import create_engine, text
from airflow.sdk import DAG
from airflow.providers.standard.operators.python import PythonOperator

# mounted path from image
SQL_FILE = Path("/opt/airflow/sql/analysis.sql")


def run_analysis_queries():
    db_url = os.getenv("NAIRAWATCH_DB_URL")                 # Get the database connection URL.

    if not db_url:
        raise ValueError("NAIRAWATCH_DB_URL is not configured.")

    sql_content = SQL_FILE.read_text(encoding="utf-8")      # Read the SQL file.

    # Separate the five SQL queries.
    queries = [query.strip() for query in sqlparse.split(sql_content) if query.strip() ]

    if len(queries) != 5:
        raise ValueError(f"Expected 5 queries, but found {len(queries)}.")
    engine = create_engine(db_url)

    try:
        with engine.connect() as connection:
            for number, query in enumerate(queries, start=1):
                logging.info("=" * 60)
                logging.info(f"BUSINESS QUESTION {number}")
                logging.info("=" * 60)

                result = pd.read_sql_query(text(query), connection)                       # Execute the SQL query.

                # Display the results in Airflow task logs.
                logging.info("\n%s", result.to_string(index=False) if not result.empty else "No records returned.")
                logging.info(f"Total records returned: {len(result)}")
    finally:
        engine.dispose()


with DAG(
    dag_id="nairawatch_analysis",
    description="Runs the five NairaWatch SQL business analyses",
    start_date=datetime(2026, 12, 10),
    schedule=None,
    catchup=False,
    tags=["nairawatch", "analysis"],
) as dag:
    execute_analysis = PythonOperator(
        task_id="execute_sql_analysis",
        python_callable=run_analysis_queries
    )
