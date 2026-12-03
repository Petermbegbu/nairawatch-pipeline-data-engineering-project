from pathlib import Path
from zoneinfo import ZoneInfo


# Project paths
PROJECT_ROOT = Path(__file__).resolve().parent.parent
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