import json
from datetime import datetime, timezone
from config import CACHE_FILE, GREECE_DOMAIN, DATA_SOURCE
from entsoe_fetch import fetch_entsoe_prices
from enex_fetch import fetch_enex_prices


def save_prices(day, records, source=DATA_SOURCE):
    """
    Save fetched records locally.
    """
    data = {
        "delivery_date": str(day),
        "downloaded_at": datetime.now(timezone.utc).isoformat(),
        "source": source,
        "bidding_zone": GREECE_DOMAIN,
        "resolution": "PT15M",
        "prices": records,
    }
    with CACHE_FILE.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    print(f"[CACHE] Saved {len(records)} records locally to {CACHE_FILE.name}")


def load_prices():
    """
    Read cached JSON file.
    """
    if not CACHE_FILE.exists():
        return None
    try:
        with CACHE_FILE.open("r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print(f"[CACHE WARNING] Failed to read cache: {e}")
        return None


def get_prices(day, source=DATA_SOURCE, force_download=False, local_file=None):
    """
    Retrieves prices from specified DATA_SOURCE ("ENTSOE" or "ENEX").
    Loads from cache if available for the requested day; fetches from network if missing.
    """
    cached = load_prices()

    # 1. Check if valid local cache exists for the requested day
    if not force_download and cached:
        if cached.get("delivery_date") == str(day) and cached.get("source") == source:
            print(f"[CACHE HIT] Loaded {len(cached['prices'])} prices for {day} ({source}) from local JSON.")
            return cached["prices"]

    # 2. Fetch fresh data from remote source (or local test file)
    if source.upper() == "ENEX":
        print(f"[FETCH] Retrieving prices from EnExGroup for {day}...")
        records = fetch_enex_prices(day, file_path=local_file)
    elif source.upper() == "ENTSOE":
        print(f"[FETCH] Retrieving prices from ENTSO-E API for {day}...")
        records = fetch_entsoe_prices(day)
    else:
        raise ValueError(f"Unknown DATA_SOURCE: {source}")

    save_prices(day, records, source=source)
    return records