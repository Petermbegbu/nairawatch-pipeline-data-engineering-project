# Import the required libraries.
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

# Import Airflow 3 DAG and Python operator.
from airflow.sdk import DAG
from airflow.providers.standard.operators.python import PythonOperator

# Import the existing pipeline functions.
from src.bronze import run_bronze_pipeline
from src.silver import run_silver_pipeline
from src.gold import run_gold_pipeline
from src.load import load_data_to_postgres


# Define the default settings for the DAG tasks.
default_args = {
    "owner": "nairawatch",
    "retries": 2,
    "retry_delay": timedelta(minutes=1)
}


# Create the NairaWatch FX pipeline DAG.
with DAG(
    dag_id="nairawatch_pipeline",
    description="Daily NairaWatch foreign exchange rate data pipeline",
    default_args=default_args,
    start_date=datetime(2026, 12, 10, tzinfo=ZoneInfo("Africa/Lagos")),
    schedule="@daily",
    catchup=False,
    max_active_runs=1,
    tags=["nairawatch", "data-engineering"]
) as dag:
    # Task 1: Extract exchange-rate data and save it in Bronze.
    bronze_task = PythonOperator(
        task_id="extract_bronze_data",
        python_callable=run_bronze_pipeline
    )

    # Task 2: Clean and validate Bronze data, then save Silver.
    silver_task = PythonOperator(
        task_id="transform_silver_data",
        python_callable=run_silver_pipeline
    )

    # Task 3: Calculate currency summaries and save Gold.
    gold_task = PythonOperator(
        task_id="generate_gold_summary",
        python_callable=run_gold_pipeline
    )

    # Task 4: Load Bronze, Silver and Gold data into PostgreSQL.
    load_task = PythonOperator(
        task_id="load_data_to_postgres",
        python_callable=load_data_to_postgres
    )

    # Define the order in which the pipeline tasks must execute.
    bronze_task >> silver_task >> gold_task >> load_task
