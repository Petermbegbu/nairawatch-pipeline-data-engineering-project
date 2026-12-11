# IMPORTS
import pandas as pd
from src.config import SILVER_DIR, TARGET_CURRENCY, GOLD_DIR
# Import the Gold data validation function.
from src.validate import validate_gold_data

# READ SILVER DATA
def read_silver_data():
    file_path = SILVER_DIR / "silver_daily_rates.parquet"
    silver_df = pd.read_parquet(file_path)

    print("\n========== SILVER DATA READ SUCCESSFULLY ==========")
    print(f"Total records: {len(silver_df)}")
    print(f"silver_df:\n {silver_df.head()}")

    return silver_df


# CALCULATE LATEST RATES
def calculate_latest_rates(silver_df):
    summary_records = []              # Create an empty list to store the latest rate for each currency.

    # Loop through each currency in the Silver DataFrame.
    for currency in silver_df["base_currency"].unique():
        # Filter the DataFrame for the current currency.
        currency_df = silver_df[silver_df["base_currency"] == currency].copy()

        # Sort records by date so the latest record appears last.
        currency_df = currency_df.sort_values("rate_date")

        # Get the exchange rate from the most recent date.
        latest_rate = currency_df.iloc[-1]["exchange_rate"]

        # Store the currency and its latest exchange rate.
        summary_records.append({"base_currency": currency, "latest_rate": latest_rate})

    # Convert the results into a DataFrame.
    latest_rates_df = pd.DataFrame(summary_records)

    print("\n========== LATEST EXCHANGE RATES CALCULATED ==========")
    print("latest_rates_df:\n", latest_rates_df)

    return latest_rates_df



# CALCULATE BEST AND WORST RATES
def calculate_best_and_worst_rates(silver_df):
    #actual_df = silver_df[silver_df["is_imputed"] == False].copy()
    actual_df = silver_df.copy()
    summary_records = []            # Create an empty list to store the summary for each currency.

    # Loop through each currency in the dataset.
    for currency in actual_df["base_currency"].unique():
        # Filter the DataFrame to get records for the current currency.
        currency_df = actual_df[actual_df["base_currency"] == currency].copy()

        best_idx = currency_df["exchange_rate"].idxmin()  # Find the row index with the lowest exchange rate.
        worst_idx = currency_df["exchange_rate"].idxmax() # Find the row index with the highest exchange rate.

        # Retrieve the complete rows for the best and worst rates.
        best_row = currency_df.loc[best_idx]
        worst_row = currency_df.loc[worst_idx]

        # Store the currency's best and worst rate information.
        summary_records.append({
            "base_currency": currency,
            "target_currency": TARGET_CURRENCY,
            "best_rate": best_row["exchange_rate"],
            "best_rate_date": best_row["rate_date"],
            "worst_rate": worst_row["exchange_rate"],
            "worst_rate_date": worst_row["rate_date"]
        })

    best_worst_df = pd.DataFrame(summary_records)        # Convert summary_records to DataFrame.

    # Display the results.
    print("\n========== BEST AND WORST RATES CALCULATED ==========")
    print("best_worst_df:\n", best_worst_df)

    # Return the summary DataFrame for the next Gold calculation.
    return best_worst_df


# ----------------------------------- TESTING ----------------------------------------
# if __name__ == "__main__":
#     silver_df = read_silver_data()
#     best_worst_df = calculate_best_and_worst_rates(silver_df)


# CALCULATE AVERAGE RATES
def calculate_average_rates(silver_df):
    summary_records = []              #Create an empty list to store the average rate for each currency.

    # Loop through each currency in the Silver DataFrame.
    for currency in silver_df["base_currency"].unique():
        # Filter the DataFrame for the current currency.
        currency_df = silver_df[silver_df["base_currency"] == currency].copy()
        average_rate = currency_df["exchange_rate"].mean()    # Calculate the average exchange rate across the entire period.

        # Store the currency and its average exchange rate.
        summary_records.append({"base_currency": currency, "average_rate": average_rate})

    # Convert the results into a DataFrame.
    average_rates_df = pd.DataFrame(summary_records)

    # Display the results.
    print("\n========== AVERAGE EXCHANGE RATES CALCULATED ==========")
    print("average_rates_df", average_rates_df)

    # Return the summary DataFrame.
    return average_rates_df


# # ----------------------------------- TESTING ----------------------------------------
# if __name__ == "__main__":
#     silver_df = read_silver_data()                      # Read the cleaned Silver data.
#     best_worst_df = calculate_best_and_worst_rates(silver_df)   # Calculate the best and worst exchange rates.
#     latest_rates_df = calculate_latest_rates_and_7days_avg(silver_df)      # Calculate the latest rates and latest 7-day average.


# 
def calculate_volatility(silver_df):
    summary_records = []        # Create an empty list to store the results for each currency.

    # Loop through each currency in the Silver DataFrame.
    for currency in silver_df["base_currency"].unique():
        # Filter records for the current currency.
        currency_df = silver_df[silver_df["base_currency"] == currency].copy()

        currency_df = currency_df.sort_values("rate_date")      # Sort records in ascending order.
        # Calculate the % change from the previous day's rate.
        currency_df["daily_pct_change"] = (currency_df["exchange_rate"].pct_change(fill_method=None) * 100)

        # Calculate volatility using the standard deviation of all daily percentage changes, including imputed values.
        volatility = currency_df["daily_pct_change"].std()

        # Store the latest change and volatility for this currency.
        summary_records.append({
            "base_currency": currency,
            "volatility": volatility
        })

    # Convert the results into a DataFrame.
    volatility_df = pd.DataFrame(summary_records)

    # Display the results.
    print("\n========== CALCULATED VOLATILITY  ==========")
    print("volatility dataframe:\n", volatility_df)

    # Return the summary DataFrame.
    return volatility_df



# # ----------------------------------- TESTING ----------------------------------------
# if __name__ == "__main__":
#     silver_df = read_silver_data()                             # Read the cleaned Silver data.
#     latest_rates_df = calculate_latest_rates(silver_df)        # Calculate the latest rates 
#     best_worst_df = calculate_best_and_worst_rates(silver_df)  # Calculate the best and worst exchange rates.
#     average_rates_df = calculate_average_rates(silver_df)      # Calculate the avg rates for each currency
#     volatility_df = calculate_volatility(silver_df)


# JOIN ALL DATAFRAMES TOGETHER
def merge_all_dataframes(silver_df):
    latest_rates_df = calculate_latest_rates(silver_df)        # Calculate the latest exchange rate for each currency.
    best_worst_df = calculate_best_and_worst_rates(silver_df)  # Calculate the best and worst exchange rates.
    average_rates_df = calculate_average_rates(silver_df)      # Calculate the average exchange rate across the period.
    volatility_df = calculate_volatility(silver_df)
    
    # Combine all four DataFrames using the base currency.
    gold_df = latest_rates_df.merge(best_worst_df, on="base_currency")      
    gold_df = gold_df.merge(average_rates_df, on="base_currency")
    gold_df = gold_df.merge(volatility_df, on="base_currency")

    print("\n========== GOLD SUMMARY CREATED ==========")
    print("gold_df:\n", gold_df)

    return gold_df



# # # ----------------------------------- TESTING ----------------------------------------
# if __name__ == "__main__":
#     silver_df = read_silver_data()                             # Read the cleaned Silver data.
#     merge_all_dataframes(silver_df)


# SAVE DATA TO GOLD LAYER
def save_gold_data(gold_df):
    file_path = GOLD_DIR / "gold_fx_summary.parquet"     # Define the output file path.
    gold_df.to_parquet(file_path, index=False)           # Save the Gold summary as a Parquet file.
    print("\n========== GOLD DATA SAVED SUCCESSFULLY ==========")
    return True


# READ DATA FROM GOLD LAYER
def read_gold_data():
    file_path = GOLD_DIR / "gold_fx_summary.parquet"               # Define input path
    read_gold_df = pd.read_parquet(file_path, engine="pyarrow")
    print("\n\n========== SUCCESSFULLY READ FROM GOLD LAYER ==========")
    print(f"read_gold_df table:\n{read_gold_df.head()}")
    print(f"read_gold_df info:\n{read_gold_df.info()}")
    return read_gold_df


# CREATE PIPELINE
def run_gold_pipeline():
    silver_df = read_silver_data()               # Read the cleaned Silver data.
    gold_df = merge_all_dataframes(silver_df)    # Merge all dataframes that was created.
    validate_gold_data(gold_df)          # Validate the Gold summary before saving it.

    if save_gold_data(gold_df):
        read_gold_data()
    else:
        raise RuntimeError("Failed to save Silver data.")
    
    print("\n========== GOLD PIPELINE COMPLETED SUCCESSFULLY ==========")



# RUN ENTIRE GOLD PIPELINE
if __name__ == "__main__":
    run_gold_pipeline()