# 1. IMPORTS
import pandas as pd
from src.config import ( BASE_CURRENCIES, BRONZE_DIR, SILVER_DIR, TARGET_CURRENCY, get_date_range )
# Import the Silver validation function.
from src.validate import validate_silver_data

start_date, end_date = get_date_range()

# 2. READ BRONZE DATA
def read_bronze_data():
    """Read the combined Bronze exchange-rate DataFrame."""
    bronze_file = BRONZE_DIR / "bronze_raw_rates.parquet"

    if not bronze_file.exists():
        raise FileNotFoundError( f"Bronze Parquet file not found: {bronze_file}")

    raw_bronze_df = pd.read_parquet(bronze_file, engine="pyarrow")

    print("\n========== BRONZE DATA READ SUCCESSFULLY ==========")
    print("Bronze records:", len(raw_bronze_df))

    return raw_bronze_df


# 3. STANDARDISE BRONZE DATA

def standardise_bronze_data(raw_bronze_df):
    """Standardise data types and currency codes."""
    silver_df = raw_bronze_df.copy()

    # Convert date columns
    silver_df["rate_date"] = pd.to_datetime(silver_df["rate_date"], errors="coerce").dt.normalize()
    silver_df["extracted_at"] = pd.to_datetime(silver_df["extracted_at"], utc=True, errors="coerce" )

    # Convert exchange rates to numeric
    silver_df["exchange_rate"] = pd.to_numeric( silver_df["exchange_rate"], errors="coerce" )

    # Standardise currency codes
    silver_df["base_currency"] = (silver_df["base_currency"].str.upper().str.strip())
    silver_df["target_currency"] = (silver_df["target_currency"].str.upper().str.strip())

    # Check required fields
    required_columns = ["rate_date", "base_currency", "target_currency", "exchange_rate", "source", "extracted_at"]

    if silver_df[required_columns].isna().any().any():
        raise ValueError(
            "Bronze data contains null values in required columns. "
            "Investigate before continuing."
        )

    return silver_df


# 5. CHECK FOR DUPLICATE RECORDS
def remove_duplicates(silver_df):
    """ Checks and removes duplicate exchange-rate records. """
    # Identify duplicate records using the three key columns
    key_columns = ["rate_date", "base_currency", "target_currency"]
    duplicates = silver_df.duplicated(subset=key_columns).sum()
    print(f"Duplicate records found: {duplicates}")  # Display the number of duplicate records

    # Remove duplicates if they exist
    if duplicates > 0:                        
        silver_df = silver_df.drop_duplicates(subset=key_columns)
        print("Duplicates removed successfully.")
    else:
        print("No duplicate records found.")        
    return silver_df



# 6. CHECK AND FILL MISSING DATE IF ANY
def fill_missing_dates(silver_df):
    end_date = silver_df["rate_date"].max()              # change the end date
    expected_dates = pd.date_range( start=start_date, end=end_date , freq="D" )
    filled_data = []

    for currency in BASE_CURRENCIES:
        currency_df = silver_df[ silver_df["base_currency"] == currency ].copy()
        missing_dates = expected_dates.difference( currency_df["rate_date"] )          # Check for missing dates

        if len(missing_dates) == 0:
            print(f"{currency}: No missing dates found.")
            currency_df["is_imputed"] = False
            filled_data.append(currency_df)
            continue

        print(f"{currency}: Missing dates found: {list(missing_dates.date)}")

        # Add missing dates to the currency_df by setting "rate_date" as index and reindexing it to fill missing gaps
        # Pandas also sets other row values of the added date to Null
        new_currency_df = currency_df.set_index("rate_date").reindex(expected_dates).sort_index()

        # Identify imputed records by checking if "exchange_rate" value is Null
        new_currency_df["is_imputed"] = new_currency_df["exchange_rate"].isna()     # Returns True/False to the "is_imputed" column

        # Forward-fill missing exchange rates first, then back fill if the first exchange rate value is Null
        new_currency_df["exchange_rate"] = (new_currency_df["exchange_rate"].ffill().bfill()) 

        new_currency_df.loc[new_currency_df["is_imputed"], "source"] = "imputed"
        # Restore other currency columns by removing null values
        new_currency_df["base_currency"] = currency               
        new_currency_df["target_currency"] = TARGET_CURRENCY
        new_currency_df.index.name = "rate_date"
        new_currency_df = new_currency_df.reset_index()             # convert "rate_date" column from index to normal column 
        filled_data.append(new_currency_df)
        
    silver_df = pd.concat(filled_data, ignore_index=True) # combine all list of dataframes into one dataframe
    
    return silver_df
    


# 7. FLAG SUSPICIOUS EXCHANGE RATES
def suspicious_rates(silver_df):
    # Sort by base_currency and date
    silver_df = silver_df.sort_values(["base_currency", "rate_date"])

    # Calculate daily percentage change for each currency
    daily_change = (silver_df.groupby("base_currency")["exchange_rate"].pct_change() * 100)

    # Flag zero, negative rates and sudden movements above 2%
    silver_df["is_suspicious"] = ((silver_df["exchange_rate"] <= 0) | (daily_change.abs() > 2))

    print("is_suspicious values count:\n", silver_df["is_suspicious"].value_counts())

    return silver_df



# 8. SAVE DATA TO SILVER LAYER
def save_silver_data(silver_df):
    output_path = SILVER_DIR / "silver_daily_rates.parquet"              # Define output path
    silver_df.to_parquet(output_path, engine="pyarrow", index=False )     # Save DataFrame as Parquet
    print("\n\n========== SAVED TO SILVER LAYER ==========")
    print(f"Saved to: {output_path}")
    return True


# 9. READ DATA FROM SILVER LAYER
def read_silver_data():
    input_path = SILVER_DIR / "silver_daily_rates.parquet"              # Define input path
    silver_df = pd.read_parquet(input_path, engine="pyarrow")
    print("\n\n========== SUCCESSFULLY READ FROM SILVER LAYER ==========")
    print(f"{silver_df.info()}")
    return silver_df


# 9. CREATE SILVER PIPELINE
def run_silver_pipeline():
    bronze_df = read_bronze_data()
    silver_df = standardise_bronze_data(bronze_df)
    silver_df = remove_duplicates(silver_df)
    silver_df = fill_missing_dates(silver_df)
    silver_df = suspicious_rates(silver_df)       # Flag suspicious exchange rates  
    validate_silver_data(silver_df)          # Validate silver dataframe before saving to silver layer

    if save_silver_data(silver_df):
        saved_silver_df = read_silver_data()

        print("\n========== SILVER PIPELINE SUMMARY ==========")
        print("saved_silver_df:", saved_silver_df.info())
        print("\nRecords per currency:")
        print(saved_silver_df["base_currency"].value_counts())

        print("\nImputed records:")
        print(saved_silver_df["is_imputed"].sum())

        print("\nSuspicious records:")
        print(saved_silver_df["is_suspicious"].sum())

    else:
        raise RuntimeError("Failed to save Silver data.")


# 10. RUN ENTIRE SILVER PIPELINE
if __name__ == "__main__":
    run_silver_pipeline()
