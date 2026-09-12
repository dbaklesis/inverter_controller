import os
from pathlib import Path
from zoneinfo import ZoneInfo
from dotenv import load_dotenv

load_dotenv()

INSTALLATION_MODE = "DIGITAL"  # "ANALOG" or "DIGITAL"
ENTSOE_API_KEY = os.getenv("ENTSOE_API_KEY")
GREECE_DOMAIN = "10YGR-HTSO-----Y"
TIMEZONE = ZoneInfo("Europe/Athens")

# BASE_DIR points to project root (one level up from src/)
BASE_DIR = Path(__file__).resolve().parent.parent

# DATA_DIR lives at project root: /inverter_controller/data
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

CACHE_FILE = DATA_DIR / "entsoe_prices.json"
ENTSOE_URL = "https://web-api.tp.entsoe.eu/api"

# Price thresholds in €/kWh for decision engine logic
PRICE_CHEAP_THRESHOLD = 0.05  # Charge battery / preferential grid use
PRICE_EXPENSIVE_THRESHOLD = 0.20  # Avoid grid / run on solar + battery