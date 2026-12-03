# ==========================================
# 1. IMPORTS
# ==========================================

from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
import requests
import time

# ==========================================
# 2. PROJECT CONFIGURATION AND CONSTANTS
# ==========================================

# Find the root directory of the project 
# (absolute path to the parent of the parent directory of this file)
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Define our data and log directories
DATA_DIR = PROJECT_ROOT / "data"
BRONZE_DIR = DATA_DIR / "bronze"
LOG_DIR = PROJECT_ROOT / "logs"

HISTORICAL_DAYS = 60                               # Historical extraction number
BASE_CURRENCIES = ["USD", "GBP", "EUR", "CNY"]     # Currencies we want to monitor
TARGET_CURRENCY = "NGN"                            # Currency we want to compare against
LAGOS_TIMEZONE = ZoneInfo("Africa/Lagos")           # Lagos timezone

PRIMARY_API_URL = "https://cdn.jsdelivr.net/npm/@fawazahmed0/currency-api@{date}/v1/currencies/{base}.json"
FALLBACK_API_URL = "https://{date}.currency-api.pages.dev/v1/currencies/{base}.json"   # Backup API host
LATEST_API_URL = "https://open.er-api.com/v6/latest/USD"  # Latest API host (for the most recent exchange rates)

# # Testing the CONSTANTS by printing the values
# if __name__ == "__main__":
#     print("Project root:", PROJECT_ROOT)
#     print("Bronze directory:", BRONZE_DIR)
#     print("Historical days:", HISTORICAL_DAYS)
#     print("Currencies:", BASE_CURRENCIES)
#     print("Target currency:", TARGET_CURRENCY)
#     print("Lagos timezone:", LAGOS_TIMEZONE)


# ==========================================
# 3. CALCULATE HISTORICAL DATES
# ==========================================

def get_historical_dates():
    """
    Generate the previous 60 complete calendar days using the Lagos timezone.
    """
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




# ==========================================
# 4. HISTORICAL API URL BUILDER 
# ==========================================

def build_historical_url(base_currency, historical_date, use_fallback=False):
    """
    Build the historical API URL for one date and base currency.
    """
    date_string = historical_date.strftime("%Y-%m-%d") # Convert date to YYYY-MM-DD format
    currency = base_currency.lower()                   # Convert currency code to lowercase

    # Select the API host
    url_template = FALLBACK_API_URL if use_fallback else PRIMARY_API_URL

    # Insert the date and currency into the URL
    url = url_template.format( date=date_string, base=currency )

    return url

# # Testing the build_historical_url function
# test_date = get_historical_dates()[0]

# primary_url = build_historical_url("USD", test_date)
# fallback_url = build_historical_url("USD", test_date, use_fallback=True)

# print("Primary URL:", primary_url)
# print("Fallback URL:", fallback_url)



# ==========================================
# 5. DOWNLOAD HISTORICAL DATA
# ==========================================

def download_historical_data(base_currency, historical_date):
    """
    Download historical exchange-rate data. Try the primary API first, then the fallback API.
    """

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
# test_date = get_historical_dates()[0]

# raw_data, source_url = download_historical_data("USD", test_date)

# print("\nDownload successful!")
# print("Source URL:", source_url)
# print("Downloaded bytes:", len(raw_data))
# print(f"First 200 characters:\n{raw_data[:200].decode("utf-8")}")



# ==========================================
# 6. SAVE RAW HISTORICAL DATA
# ==========================================

def save_historical_data(base_currency, historical_date, raw_data):
    """
    Save the original API response in the Bronze layer.
    """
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




# ==========================================
# 7. EXTRACT ALL HISTORICAL DATA
# ==========================================

def extract_historical_data():
    """Download and save historical exchange rates for all dates and base currencies."""
    
    historical_dates = get_historical_dates()        # Get the past 60 complete calendar dates
    # Keep track of successful and failed downloads
    successful_downloads = 0
    failed_downloads = 0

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

                print(f"Saved successfully: {saved_file}")
            except Exception as error:
                # Record the failure and continue with the next currency
                failed_downloads += 1

                print( f"FAILED: {base_currency} for {historical_date}: {error}")

    # Display the final extraction summary
    print("\n========== EXTRACTION SUMMARY ==========")
    print(f"Successful downloads: {successful_downloads}")
    print(f"Failed downloads: {failed_downloads}")
    print(f"Total attempted: {successful_downloads + failed_downloads}")




# ==========================================
# 8. DOWNLOAD LATEST EXCHANGE RATES
# ==========================================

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




# ==========================================
# 9. SAVE LATEST EXCHANGE RATES
# ==========================================

def save_latest_data(raw_data):
    """ Save the original latest API response in the Bronze layer. """
    
    today = datetime.now(LAGOS_TIMEZONE).date()    # Get today's date using the Lagos timezone
    date_string = today.strftime("%Y-%m-%d")       # Format the date as YYYY-MM-DD

    file_path = BRONZE_DIR / f"latest/{date_string}.json"      # Build the file path
    file_path.parent.mkdir(parents=True, exist_ok=True)        # Create the folder if it does not exist
    file_path.write_bytes(raw_data)                            # Save the original response without modifying it

    return file_path




# ==========================================
# 10. EXTRACT LATEST EXCHANGE RATES
# ==========================================

def extract_latest_data():
    """ Download and save today's latest exchange rates. """

    raw_data = download_latest_data()                          # Download the latest API response
    saved_file = save_latest_data(raw_data)                    # Save the original response in the Bronze layer

    print(f"Latest rates saved successfully: {saved_file}")

    return saved_file




# ==========================================
# 11. RUN EXTRACTION WHEN FILE IS EXECUTED
# ==========================================

if __name__ == "__main__":
    # Extract historical exchange rates
    extract_historical_data()

    # Extract today's latest exchange rates
    extract_latest_data()
