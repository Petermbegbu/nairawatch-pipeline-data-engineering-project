from pathlib import Path
from zoneinfo import ZoneInfo
from datetime import datetime, timedelta


# Project paths
PROJECT_ROOT = Path(__file__).resolve().parent.parent         # find parent root folder (nairawatch-pipeline/)
DATA_DIR = PROJECT_ROOT / "data"
BRONZE_DIR = DATA_DIR / "bronze"
SILVER_DIR = DATA_DIR / "silver"
GOLD_DIR = DATA_DIR / "gold"

# Extraction settings
HISTORICAL_DAYS = 60
BASE_CURRENCIES = ["USD", "GBP", "EUR", "CNY"]
TARGET_CURRENCY = "NGN"
LAGOS_TIMEZONE = ZoneInfo("Africa/Lagos")

# API endpoints
PRIMARY_API_URL = "https://cdn.jsdelivr.net/npm/@fawazahmed0/currency-api@{date}/v1/currencies/{base}.json"
FALLBACK_API_URL = "https://{date}.currency-api.pages.dev/v1/currencies/{base}.json"
LATEST_API_URL = "https://open.er-api.com/v6/latest/USD"



def get_date_range():
    today = datetime.now(LAGOS_TIMEZONE).date()                     # Get today's date in Lagos
    end_date = today - timedelta(days=1)                            # Calculate the last historical date
    start_date = end_date - timedelta( days=HISTORICAL_DAYS - 1 )   # Calculate the first historical date

    return start_date, end_date