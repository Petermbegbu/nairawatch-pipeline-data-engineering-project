import os
import pandas as pd
from sqlalchemy import create_engine, text
from src.config import BRONZE_DIR, SILVER_DIR, GOLD_DIR

# Read the database connection URL from the container environment.
DATABASE_URL = os.getenv("NAIRAWATCH_DB_URL")

# CREAT DATABASE ENGINE
def get_database_engine():
    # Check that the database connection URL is available.
    if not DATABASE_URL:
        raise ValueError("NAIRAWATCH_DB_URL environment variable is not set.")
    
    # Create and return the SQLAlchemy database engine.
    engine = create_engine( DATABASE_URL, pool_pre_ping=True )

    return engine

# READ PARQUET FILE
def read_parquet_files():
    # Define the locations of the three Parquet files.
    bronze_file = BRONZE_DIR / "bronze_raw_rates.parquet"
    silver_file = SILVER_DIR / "silver_daily_rates.parquet"
    gold_file = GOLD_DIR / "gold_fx_summary.parquet"

    # Check that all three files exist before loading.
    for file_path in [bronze_file, silver_file, gold_file]:
        if not file_path.exists():
            raise FileNotFoundError(f"Parquet file not found: {file_path}")

    # Read the Parquet files into Pandas DataFrames.
    bronze_df = pd.read_parquet(bronze_file)
    silver_df = pd.read_parquet(silver_file)
    gold_df = pd.read_parquet(gold_file)

    return bronze_df, silver_df, gold_df


# LOAD DATA TO POSTGRES
def load_data_to_postgres():
    # Create the database engine.
    engine = get_database_engine()

    # Read the Bronze, Silver and Gold Parquet files.
    bronze_df, silver_df, gold_df = read_parquet_files()

    # Define the tables and their corresponding DataFrames.
    tables = [
        ("bronze", "raw_rates", bronze_df),
        ("silver", "daily_rates", silver_df),
        ("gold", "fx_summary", gold_df)
    ]

    # Load all three DataFrames within one database transaction.
    # If any load fails, the database changes are rolled back.
    with engine.begin() as connection:
        # Clear the previous pipeline snapshot while preserving
        # the existing table structures and primary key constraints.
        connection.execute(text("""
            TRUNCATE TABLE
                bronze.raw_rates,
                silver.daily_rates,
                gold.fx_summary;
        """))

        # Insert the latest data into each PostgreSQL table.
        for schema, table, dataframe in tables:
            dataframe.to_sql(
                name=table,
                con=connection,
                schema=schema,
                if_exists="append",
                index=False,
                chunksize=1000
            )

            # Print the number of records loaded into the table.
            print(f"Loaded {len(dataframe)} records into " f"{schema}.{table}")

    # Close the database engine after loading.
    engine.dispose()

    print("\n========== DATABASE LOADING COMPLETED ==========")


if __name__ == "__main__":
    # Run the loading process when this file is executed directly.
    load_data_to_postgres()
