import os
import json
from pathlib import Path
from zoneinfo import ZoneInfo
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

CONFIG_JSON_FILE = BASE_DIR / "config.json"
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)
CACHE_FILE = DATA_DIR / "prices_cache.json"

DEFAULT_JSON_CONFIG = {
    "INSTALLATION_MODE": "DIGITAL",
    "DATA_SOURCE": "ENEX",
    "ENABLE_REAL_RS232": False,
    "RS232_PORT": "/dev/ttyUSB0",
    "GREECE_DOMAIN": "10YGR-HTSO-----Y",
    "PRICE_CHEAP_THRESHOLD": 0.05,
    "PRICE_EXPENSIVE_THRESHOLD": 0.20
}

def load_json_config():
    if not CONFIG_JSON_FILE.exists():
        print(f"[CONFIG WARNING] {CONFIG_JSON_FILE.name} not found. Creating default template...")
        try:
            with CONFIG_JSON_FILE.open("w", encoding="utf-8") as f:
                json.dump(DEFAULT_JSON_CONFIG, f, indent=2, ensure_ascii=False)
        except OSError as err:
            print(f"[CONFIG ERROR] Could not write {CONFIG_JSON_FILE.name}: {err}")
            return DEFAULT_JSON_CONFIG

    try:
        with CONFIG_JSON_FILE.open("r", encoding="utf-8") as f:
            print(f"[CONFIG] Loaded settings from {CONFIG_JSON_FILE.name}")
            return json.load(f)
    except Exception as err:
        print(f"[CONFIG ERROR] Failed to parse {CONFIG_JSON_FILE.name}: {err}")
        return DEFAULT_JSON_CONFIG


_cfg = load_json_config()

ENTSOE_API_KEY = os.getenv("ENTSOE_API_KEY", "")

INSTALLATION_MODE = _cfg.get("INSTALLATION_MODE", "DIGITAL")
DATA_SOURCE = _cfg.get("DATA_SOURCE", "ENEX")
ENABLE_REAL_RS232 = _cfg.get("ENABLE_REAL_RS232", False)
RS232_PORT = _cfg.get("RS232_PORT", "/dev/ttyUSB0")
GREECE_DOMAIN = _cfg.get("GREECE_DOMAIN", "10YGR-HTSO-----Y")

PRICE_CHEAP_THRESHOLD = _cfg.get("PRICE_CHEAP_THRESHOLD", 0.05)
PRICE_EXPENSIVE_THRESHOLD = _cfg.get("PRICE_EXPENSIVE_THRESHOLD", 0.20)

TIMEZONE = ZoneInfo("Europe/Athens")
ENTSOE_URL = "https://web-api.tp.entsoe.eu/api"