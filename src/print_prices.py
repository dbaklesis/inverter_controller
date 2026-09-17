import json
from datetime import datetime
from config import CACHE_FILE, DATA_SOURCE


def load_cached_prices():
    """
    Reads local JSON cache file.
    """
    if not CACHE_FILE.exists():
        print(f"Error: Cache file not found at {CACHE_FILE}")
        return None

    try:
        with CACHE_FILE.open("r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print(f"Error loading JSON file: {e}")
        return None


def display_human_readable_prices():
    """
    Formats and prints JSON price data into a human-readable table.
    """
    data = load_cached_prices()
    if not data:
        return

    delivery_date = data.get("delivery_date", "Unknown")
    downloaded_at = data.get("downloaded_at", "Unknown")
    bidding_zone = data.get("bidding_zone", "Unknown")
    prices = data.get("prices", [])

    # Format download timestamp if available
    if downloaded_at != "Unknown":
        try:
            dt_download = datetime.fromisoformat(downloaded_at)
            downloaded_at = dt_download.strftime("%Y-%m-%d %H:%M:%S UTC")
        except ValueError:
            pass

    print("\n" + "=" * 65)
    print(f"         {DATA_SOURCE} DAY-AHEAD ELECTRICITY PRICES (GREECE)         ")
    print("=" * 65)
    print(f" Delivery Date  : {delivery_date}")
    print(f" Bidding Zone   : {bidding_zone}")
    print(f" Downloaded At  : {downloaded_at}")
    print(f" Total Records  : {len(prices)} intervals (15-min resolution)")
    print("=" * 65)
    print(f"{'#':<4} | {'Time (Local)':<14} | {'€/MWh':<12} | {'€/kWh':<12}")
    print("-" * 65)

    for record in prices:
        pos = record.get("position", "-")
        dt_str = record.get("datetime", "")
        price_mwh = record.get("price_mwh", 0.0)
        price_kwh = record.get("price_kwh", 0.0)

        # Parse ISO timestamp to readable format (HH:MM)
        try:
            dt_obj = datetime.fromisoformat(dt_str)
            time_formatted = dt_obj.strftime("%H:%M")
        except ValueError:
            time_formatted = dt_str

        print(
            f"{pos:<4} | "
            f"{time_formatted:<14} | "
            f"{price_mwh:10.2f}   | "
            f"{price_kwh:10.5f}"
        )

    print("=" * 65 + "\n")


if __name__ == "__main__":
    display_human_readable_prices()