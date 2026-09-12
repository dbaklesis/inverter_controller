import json
from datetime import datetime, timezone
from config import CACHE_FILE, GREECE_DOMAIN
from entsoe_fetch import fetch_entsoe_prices

def save_prices(day, records):
    """
    Saves price dataset locally to eliminate repeat API calls.
    """
    data = {
        "delivery_date": str(day),
        "downloaded_at": datetime.now(timezone.utc).isoformat(),
        "source": "ENTSO-E",
        "bidding_zone": GREECE_DOMAIN,
        "resolution": "PT15M",
        "prices": records,
    }
    with CACHE_FILE.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    print(f"[CACHE] Saved {len(records)} records locally to {CACHE_FILE.name}")


def load_prices():
    """
    Reads cached JSON file if present.
    """
    if not CACHE_FILE.exists():
        return None
    try:
        with CACHE_FILE.open("r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError) as err:
        print(f"[CACHE WARNING] Failed to parse cache file: {err}")
        return None


def get_prices(day, force_download=False):
    """
    Retrieves prices. Only contacts ENTSO-E if the local cache 
    is missing, stale for the requested delivery date, or force_download is True.
    """
    cached = load_prices()

    if not force_download and cached:
        if cached.get("delivery_date") == str(day):
            print(f"[CACHE HIT] Loaded prices for {day} from local JSON. (No API call made)")
            return cached["prices"]
        else:
            print(f"[CACHE STALE] Stored date ({cached.get('delivery_date')}) != Requested date ({day}).")

    print(f"[API CALL] Fetching fresh prices from ENTSO-E for {day}...")
    records = fetch_entsoe_prices(day)
    save_prices(day, records)
    return records