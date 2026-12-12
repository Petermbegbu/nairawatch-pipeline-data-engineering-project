# 1. IMPORTS
import json
import requests
import pandas as pd
from datetime import datetime, timedelta, timezone
# 1. GET ALL PROJECT CONFIGURATION AND CONSTANTS
from src.config import ( BASE_CURRENCIES, BRONZE_DIR, FALLBACK_API_URL, HISTORICAL_DAYS, get_date_range, 
                         LAGOS_TIMEZONE, LATEST_API_URL, PRIMARY_API_URL, TARGET_CURRENCY)
from src.validate import validate_bronze_data

start_date, end_date = get_date_range()          


# # Testing the CONSTANTS by printing the values
# if __name__ == "__main__":
#     print("Project root:", PROJECT_ROOT)
#     print("Bronze directory:", BRONZE_DIR)
#     print("Historical days:", HISTORICAL_DAYS)
#     print("Currencies:", BASE_CURRENCIES)
#     print("Target currency:", TARGET_CURRENCY)
#     print("Lagos timezone:", LAGOS_TIMEZONE)


# 3. CALCULATE HISTORICAL DATES

def get_historical_dates():
    """ Generate the previous 60 complete calendar days using the Lagos timezone."""
    today = datetime.now(LAGOS_TIMEZONE).date()          # Get today's date in Lagos
    historical_dates = []                                # Create an empty list to store our dates

    # Go backwards from yesterday for 60 days
    for days_num in range(1, HISTORICAL_DAYS + 1):
        historical_date = today - timedelta(days=days_num)    # Subtract days_num from today to get the historical date
        historical_dates.append(historical_date)              # Add the date to our list

    return historical_dates

# # Testing the get_historical_dates function
# if __name__ == "__main__":
#     dates = get_historical_dates()
#     print("Number of Dates:", len(dates))  
#     print("First Date:", dates[0])
#     print("Last Date:", dates[-1])




# 4. HISTORICAL API URL BUILDER 

def build_historical_url(base_currency, historical_date, use_fallback=False):
    """ Build the historical API URL for one date and base currency. """

    date_string = historical_date.strftime("%Y-%m-%d") # Convert date to YYYY-MM-DD format
    currency = base_currency.lower()                   # Convert currency code to lowercase
    url_template = FALLBACK_API_URL if use_fallback else PRIMARY_API_URL   # Select the API host
    url = url_template.format( date=date_string, base=currency )  # Insert the date and currency into the URL

    return url

# # Testing the build_historical_url function
# test_date = get_historical_dates()[0]

# primary_url = build_historical_url("USD", test_date)
# fallback_url = build_historical_url("USD", test_date, use_fallback=True)

# print("Primary URL:", primary_url)
# print("Fallback URL:", fallback_url)



# 5. DOWNLOAD HISTORICAL DATA

def download_historical_data(base_currency, historical_date):
    """ Download historical exchange-rate data. Try the primary API first, then the fallback API. """

    # Try the primary API first, then the fallback
    for use_fallback in [False, True]:
        # Build the appropriate URL
        url = build_historical_url( base_currency, historical_date, use_fallback )

        try:
            print(f"Requesting: {url}")
            response = requests.get(url, timeout=30)   # Send the HTTP request
            response.raise_for_status()                # Check whether the request was successful
            return response.content, url               # Return the response and the URL used

        except requests.RequestException as error:
            print(f"Request failed: {error}")

        # Note: If the primary API failed, the loop moves to the fallback

    # Both API hosts failed
    raise RuntimeError( f"Could not download {base_currency} rates for {historical_date} ")



# # Test downloading one historical currency response
# if __name__ == "__main__":
#     test_date = get_historical_dates()[0]
#     raw_data, source_url = download_historical_data("USD", test_date)
#     print("\nDownload successful!")
#     print("Source URL:", source_url)
#     print("Downloaded bytes:", len(raw_data))
#     print(f"First 200 characters:\n{raw_data[:200].decode("utf-8")}")



# 6. SAVE RAW HISTORICAL DATA

def save_historical_data(base_currency, historical_date, raw_data):
    """ Save the original API response in the Bronze layer. """
    date_string = historical_date.strftime("%Y-%m-%d")    # Convert date to YYYY-MM-DD format

    # Build the file path using the currency and date
    file_path = BRONZE_DIR / f"historical/{base_currency.upper()}/{date_string}.json"
    file_path.parent.mkdir(parents=True, exist_ok=True)   # create the parent directory if it doesn't exist

    file_path.write_bytes(raw_data)          # Save the original response without modifying it

    return file_path


# # Test saving one historical currency response
# if __name__ == "__main__":
#     test_date = get_historical_dates()[0]          # Get one historical date
#     raw_data, source_url = download_historical_data( "USD", test_date )  # Download USD historical data
#     saved_file = save_historical_data("USD", test_date, raw_data )       # Save the downloaded data in Bronze

#     # Display the result
#     print("\nData saved successfully!")
#     print("File location:", saved_file)
#     print("File exists:", saved_file.exists())
#     print("File size:", saved_file.stat().st_size, "bytes")




# 7. EXTRACT ALL HISTORICAL DATA

def extract_historical_data():
    """ Download and save historical exchange rates for all dates and base currencies."""
    historical_dates = get_historical_dates()        # Get the past 60 complete calendar dates

    # Keep track of successful and failed downloads
    failed_records = []
    failed_downloads = 0
    successful_downloads = 0

    # Go through each historical date
    for historical_date in historical_dates:
        for base_currency in BASE_CURRENCIES:                    # Download data for each base currency
            try:
                print(f"\nProcessing {base_currency} for {historical_date}")

                # Download the original API response
                raw_data, source_url = download_historical_data(base_currency, historical_date)

                # Save the original response in the Bronze folder
                saved_file = save_historical_data(base_currency, historical_date, raw_data)
                successful_downloads += 1

                print(f"Saved successfully: {saved_file.name}")
            except Exception as error:
                # Record the failure and continue with the next currency
                failed_downloads += 1
                failed_records.append({historical_date, base_currency})

                print(f"FAILED: {base_currency} for {historical_date}: {error}")

    # Display the final extraction summary
    print("\n========== EXTRACTION SUMMARY ==========")
    print(f"Successful downloads: {successful_downloads}")
    print(f"Failed downloads: {failed_downloads}")
    print(f"failed_records: {failed_records}")
    print(f"Total attempted: {successful_downloads + failed_downloads}")





# 8. DOWNLOAD LATEST EXCHANGE RATES

def download_latest_data():
    """ Download the latest exchange rates from ExchangeRate-API."""

    try:
        print(f"\nRequesting latest rates from: {LATEST_API_URL}")

        response = requests.get(LATEST_API_URL, timeout=30)  # Send a request to the API
        response.raise_for_status()                          # Check whether the request was successful

        return response.content                              # Return the original API response
    except requests.RequestException as error:
        print(f"Latest rates download failed: {error}")
        raise




# 9. SAVE LATEST EXCHANGE RATES

def save_latest_data(raw_data):
    """ Save the original latest API response in the Bronze layer. """
    
    today = datetime.now(LAGOS_TIMEZONE).date()    # Get today's date using the Lagos timezone
    date_string = today.strftime("%Y-%m-%d")       # Format the date as YYYY-MM-DD

    file_path = BRONZE_DIR / f"latest/{date_string}.json"      # Build the file path
    file_path.parent.mkdir(parents=True, exist_ok=True)        # Create the folder if it does not exist
    file_path.write_bytes(raw_data)                            # Save the original response without modifying it

    return file_path




# 10. EXTRACT LATEST EXCHANGE RATES

def extract_latest_data():
    """ Download and save today's latest exchange rates. """

    raw_data = download_latest_data()                          # Download the latest API response
    saved_file = save_latest_data(raw_data)                    # Save the original response in the Bronze layer

    print(f"Latest rates saved successfully: {saved_file}")

    return saved_file


# 11. READ HISTORICAL BRONZE DATA
def read_historical_bronze_data():
    """Read saved historical JSON files and extract their exchange rates."""
    bronze_historical_files = []
    historical_records_list = []
    latest_rate_date = read_latest_bronze_data()[0]["rate_date"]

    for base_currency in BASE_CURRENCIES:
        historical_files = sorted((BRONZE_DIR / f"historical/{base_currency}").glob("*.json"))

        for file_path in historical_files:
            file_date = datetime.strptime( file_path.stem, "%Y-%m-%d").date()  # Convert the filename into a date
            if start_date <= file_date <= end_date and file_date < latest_rate_date:  # Keep only files within the 60-day period
                bronze_historical_files.append((base_currency, file_path))    

    for base_currency, file in bronze_historical_files:
        with open(file, "r") as json_file:
            raw_data = json.load(json_file)

        rate_date = raw_data["date"]
        currency = base_currency.lower()
        exchange_rate = float(raw_data[currency][TARGET_CURRENCY.lower()])
        # Use the file's modification time as the extraction timestamp
        extracted_at = datetime.now(LAGOS_TIMEZONE).replace(second=0, microsecond=0)

        historical_records_list.append({
            "rate_date": rate_date,
            "base_currency": base_currency,
            "target_currency": TARGET_CURRENCY,
            "exchange_rate": exchange_rate,
            "source": "historical_api",
            "extracted_at": extracted_at
        })

    return historical_records_list


# 12. READ LATEST BRONZE DATA
def read_latest_bronze_data():
    """Read the saved latest JSON file and extract exchange rates."""

    latest_folder = BRONZE_DIR / "latest"
    latest_files = sorted(latest_folder.glob("*.json"))

    if not latest_files:
        raise FileNotFoundError("No latest Bronze files found.")

    latest_file = latest_files[-1]

    with open(latest_file, "r") as json_file:
        raw_data = json.load(json_file)

    if raw_data.get("result") != "success":
        raise ValueError("Latest API extraction was unsuccessful.")

    if raw_data.get("base_code") != "USD":
        raise ValueError("Expected USD as the latest API base currency.")

    rates = raw_data["rates"]

    usd_to_ngn = float(rates["NGN"])
    rate_date = ( pd.to_datetime(raw_data["time_last_update_utc"], utc=True).tz_convert(LAGOS_TIMEZONE).date())
    extracted_at = datetime.now(LAGOS_TIMEZONE).replace(second=0, microsecond=0)

    latest_records_list = []

    for currency in BASE_CURRENCIES:
        if currency == "USD":
            exchange_rate = usd_to_ngn
        else:
            exchange_rate = usd_to_ngn / float(rates[currency])

        latest_records_list.append({
            "rate_date": rate_date,
            "base_currency": currency,
            "target_currency": TARGET_CURRENCY,
            "exchange_rate": exchange_rate,
            "source": "latest_api",
            "extracted_at": extracted_at
        })

    return latest_records_list



# 13. COMBINE BRONZE DATA
def create_bronze_dataframe():
    """Combine historical and latest exchange rates into one DataFrame."""

    latest_records_list = read_latest_bronze_data()
    historical_records_list = read_historical_bronze_data()

    all_records_list = latest_records_list + historical_records_list 
    bronze_raw_rates_df = pd.DataFrame(all_records_list)
    # convert date columns to a consistent pandas datetime
    bronze_raw_rates_df["rate_date"] = pd.to_datetime(bronze_raw_rates_df["rate_date"])
    bronze_raw_rates_df["extracted_at"] = pd.to_datetime(bronze_raw_rates_df["extracted_at"], utc=True )

    return bronze_raw_rates_df


# 14. SAVE BRONZE DATAFRAME
def save_bronze_dataframe(bronze_raw_rates_df):
    """Save combined historical and latest data as a Bronze Parquet file."""

    bronze_file = BRONZE_DIR / "bronze_raw_rates.parquet"
    bronze_raw_rates_df.to_parquet( bronze_file, engine="pyarrow", index=False )
    print(f"Bronze DataFrame saved successfully to: {bronze_file}")

    return bronze_file



# 15. CREATE run_bronze_pipeline()
def run_bronze_pipeline():
    extract_historical_data()
    extract_latest_data()
    bronze_df = create_bronze_dataframe()    
    validate_bronze_data(bronze_df)            # Validate Bronze DataFrame before saving
    save_bronze_dataframe(bronze_df)           # Save to the bronze layer

    print("\n========== BRONZE DATA SUMMARY ==========")
    print(bronze_df.head())
    print("\nShape:", bronze_df.shape)
    print("\nbronze_raw_rates_df info:")
    print(bronze_df.info())



# 15. RUN BRONZE PIPELINE
if __name__ == "__main__":
    run_bronze_pipeline()