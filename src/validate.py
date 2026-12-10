# Import pandas for DataFrame operations and data validation.
import pandas as pd
# Import the project configuration settings.
from src.config import ( BASE_CURRENCIES, TARGET_CURRENCY, HISTORICAL_DAYS )

# Define the required columns for the Bronze datasets.
BRONZE_REQUIRED_COLUMNS = ["rate_date", "base_currency", "target_currency", "exchange_rate", "source", "extracted_at"]

# Define the additional columns required in the Silver dataset.
SILVER_REQUIRED_COLUMNS = BRONZE_REQUIRED_COLUMNS + ["is_imputed", "is_suspicious"]

# Define the required columns for the Gold summary dataset.
GOLD_REQUIRED_COLUMNS = ["base_currency", "latest_rate", "target_currency", "best_rate", "best_rate_date", 
                         "worst_rate", "worst_rate_date", "average_rate", "volatility"]


# Validate that a DataFrame contains all required columns.
def validate_required_columns(df, required_columns):
    # Identify columns that are missing from the DataFrame.
    missing_columns = [ column for column in required_columns if column not in df.columns ]

    # Stop execution if any required columns are missing.
    if missing_columns:
        raise ValueError( f"Missing required columns: {missing_columns}")

    print("Required columns validation passed.")

    return True                 # Return True to indicate successful validation.


# Check whether the DataFrame contains duplicate business records.
def validate_duplicates(df):
    # Define the columns that uniquely identify a daily currency rate.
    business_keys = [ "rate_date", "base_currency", "target_currency" ]

    # Count records that are duplicated.
    duplicate_count = df.duplicated(subset=business_keys).sum()

    # Raise an error if duplicate records are found.
    if duplicate_count > 0:
        raise ValueError(f"Found {duplicate_count} duplicate records.")

    print("Duplicate validation passed.")

    return True                   # Return True to indicate successful validation.


# Validate exchange-rate values.
def validate_exchange_rates(df):
    # Convert exchange rates to numeric values for checking.
    rates = pd.to_numeric(df["exchange_rate"], errors="coerce")

    invalid_count = rates.isna().sum()             # Count missing or non-numeric exchange-rate values.
    non_positive_count = (rates <= 0).sum()        # Count exchange rates that are zero or negative.

    # Raise an error if invalid numeric values are found.
    if invalid_count > 0:
        raise ValueError(f"Found {invalid_count} missing or non-numeric rates.")

    # Raise an error if rates are zero or negative.
    if non_positive_count > 0:
        raise ValueError(f"Found {non_positive_count} non-positive rates.")

    print("Exchange-rate validation passed.")           # Confirm that all exchange rates are valid.

    return True                    # Return True to indicate successful validation.



# Validate the currency codes used in the dataset.
def validate_currency_codes(df):
    invalid_base = ~df["base_currency"].isin(BASE_CURRENCIES)    # Check that all base currencies belong to the configured list.
    invalid_target = df["target_currency"] != TARGET_CURRENCY    # Check that all target currencies match the configured target.

    invalid_count = (invalid_base | invalid_target).sum()        # Count records containing invalid currency codes.

    # Raise an error if unexpected currency codes are found.
    if invalid_count > 0:
        raise ValueError( f"Found {invalid_count} records with invalid currency codes.")

    print("Currency-code validation passed.")              # Confirm that all currency codes are valid.

    return True       # Return True to indicate successful validation.


# Validate that required fields do not contain missing values.
def validate_missing_values(df):
    # Define fields that must always contain values.
    required_fields = ["rate_date", "base_currency", "target_currency", "exchange_rate", "source", "is_imputed", "is_suspicious"
]
    # Keep only required fields that exist in the DataFrame.
    available_fields = [column for column in required_fields if column in df.columns]

    missing_values = df[available_fields].isna().sum()      # Count missing values across the required fields.
    missing_values = missing_values[ missing_values > 0 ]   # Keep only columns that contain missing values.

    # Raise an error if required fields contain missing values.
    if not missing_values.empty:
        raise ValueError(f"Missing values found:\n{missing_values}" )

    print("Missing-value validation passed.")    # Confirm that all required fields are populated.

    return True                                  # Return True to indicate successful validation.



# Check whether the dataset contains suspicious exchange-rate movements.
def validate_suspicious_rates(df):
    suspicious_count = df["is_suspicious"].sum()       # Count records already flagged as suspicious in Silver.

    # Print a warning instead of stopping the pipeline.
    if suspicious_count > 0:
        print(f"WARNING: {suspicious_count} suspicious exchange-rate records found.")

    print("Suspicious-rate validation completed.")    # Confirm that the suspicious-rate check was completed.

    return suspicious_count                           # Return the number of suspicious records for reporting.



# Validate the expected number of records in the Silver dataset.
def validate_record_count(df):
    # Calculate the expected historical records for all currencies.
    expected_historical = ( HISTORICAL_DAYS * len(BASE_CURRENCIES))

    # Add one latest-rate record for each configured currency.
    expected_total = (expected_historical + len(BASE_CURRENCIES))

    actual_total = len(df)               # Compare the actual record count with the expected count.

    # Raise an error if the record count is unexpected.
    if actual_total != expected_total:
        raise ValueError( f"Expected {expected_total} records, but found {actual_total}.")

    # Confirm that the expected number of records exists.
    print( f"Record-count validation passed: {actual_total} records." )

    return True         # Return True to indicate successful validation.



# Run all Bronze dataset validation checks.
def validate_bronze_data(bronze_df):
    # Print a heading to identify the validation stage.
    print("\n========== BRONZE DATA VALIDATION ==========")

    validate_required_columns( bronze_df, BRONZE_REQUIRED_COLUMNS)   # Check that all Bronze columns are available.
    validate_duplicates(bronze_df)               # Check for duplicate daily currency records.
    validate_exchange_rates(bronze_df)           # Check that exchange rates are valid and positive.
    validate_currency_codes(bronze_df)           # Check that the currency codes are expected.
    print("Bronze data validation completed successfully.")     # Confirm that all Bronze validation checks passed.

    return True       # Return True to indicate successful validation.


# Run all Silver dataset validation checks.
def validate_silver_data(silver_df):
    # Print a heading to identify the validation stage.
    print("\n========== SILVER DATA VALIDATION ==========")

    validate_required_columns( silver_df, SILVER_REQUIRED_COLUMNS )    # Check that all Silver columns are available.
    validate_duplicates(silver_df)               # Check for duplicate daily currency records.
    validate_exchange_rates(silver_df)           # Check that exchange rates are valid and positive.
    validate_currency_codes(silver_df)           # Check that the currency codes are expected.
    validate_missing_values(silver_df)           # Check that required Silver fields have no missing values.
    validate_suspicious_rates(silver_df)         # Report suspicious exchange-rate movements.
    validate_record_count(silver_df)             # Check whether the expected number of records exists.
    print("Silver data validation completed successfully.")      # Confirm that all Silver validation checks passed.

    return True              # Return True to indicate successful validation.



# Validate the Gold summary dataset.
def validate_gold_data(gold_df):
    # Print a heading to identify the validation stage.
    print("\n========== GOLD DATA VALIDATION ==========")

    # Check that all required Gold columns are available.
    validate_required_columns( gold_df, GOLD_REQUIRED_COLUMNS )

    # Check that each currency appears only once in the summary.
    duplicate_count = gold_df["base_currency"].duplicated().sum()

    # Raise an error if duplicate currency summaries are found.
    if duplicate_count > 0:
        raise ValueError( f"Found {duplicate_count} duplicate currency summaries." )
    print("Gold duplicate validation passed.")      # Confirm that no duplicate currency summaries exist.
 
    expected_currencies = set(BASE_CURRENCIES)            # Check that all expected currencies are represented.
    actual_currencies = set(gold_df["base_currency"])     # Get the currencies available in the Gold DataFrame.

    # Compare expected and actual currency coverage.
    if actual_currencies != expected_currencies:
        raise ValueError(f"Currency coverage mismatch. Expected {expected_currencies}, but found {actual_currencies}.")
    print("Gold currency coverage validation passed.")      # Confirm that all expected currencies are present.


    # Define the Gold columns that must contain positive numeric rates.
    rate_columns = ["latest_rate", "best_rate", "worst_rate", "average_rate" ]

    # Convert each rate column to numeric and check for invalid values.
    for column in rate_columns:
        # Convert values to numeric, marking invalid values as missing.
        values = pd.to_numeric( gold_df[column], errors="coerce")

        # Check for missing, non-numeric, zero, or negative rates.
        if values.isna().any() or (values <= 0).any():
            raise ValueError( f"Invalid values found in Gold column: {column}")
    print("Gold exchange-rate validation passed.")      # Confirm that all Gold exchange rates are valid.


    # Check that volatility values are numeric and non-negative.
    volatility = pd.to_numeric( gold_df["volatility"], errors="coerce")

    # Raise an error if volatility contains invalid values.
    if volatility.isna().any() or (volatility < 0).any():
        raise ValueError( "Gold volatility contains missing, invalid, or negative values." )

    print("Gold volatility validation passed.")

    # Check that the best rate is not greater than the worst rate.
    invalid_rate_range = ( gold_df["best_rate"] > gold_df["worst_rate"] )

    # Raise an error if the best and worst rates are inconsistent.
    if invalid_rate_range.any():
        raise ValueError( "Gold best-rate and worst-rate values are inconsistent." )

    # Confirm that best and worst rates are correctly ordered.
    print("Gold best/worst rate validation passed.")

    # Check that the dates associated with best and worst rates exist.
    date_columns = [ "best_rate_date", "worst_rate_date" ]

    # Loop through each date column and check for missing dates.
    for column in date_columns:
        # Raise an error if any date is missing.
        if gold_df[column].isna().any():
            raise ValueError( f"Missing dates found in Gold column: {column}" )

    print("Gold date validation passed.")     # Confirm that all Gold summary dates are present.

    print("Gold data validation completed successfully.")     # Confirm that all Gold validation checks passed.

    return True        # Return True to indicate successful validation.

