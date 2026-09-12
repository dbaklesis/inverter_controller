import os
import json
from pathlib import Path
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import requests
from dotenv import load_dotenv


# ============================================================
# CONFIGURATION
# ============================================================

INSTALLATION_MODE = "DIGITAL"

ENTSOE_API_KEY = os.getenv("ENTSOE_API_KEY")
GREECE_DOMAIN = "10YGR-HTSO-----Y"

TIMEZONE = ZoneInfo("Europe/Athens")

# Folder containing this Python file
BASE_DIR = Path(__file__).resolve().parent

# Local data directory
DATA_DIR = BASE_DIR / "data"

# Create data directory if it does not exist
DATA_DIR.mkdir(parents=True, exist_ok=True)

# ENTSO-E local cache
CACHE_FILE = DATA_DIR / "entsoe_prices.json"

ENTSOE_URL = "https://web-api.tp.entsoe.eu/api"


# ============================================================
# LOAD ENVIRONMENT
# ============================================================

load_dotenv()

ENTSOE_API_KEY = os.getenv("ENTSOE_API_KEY")


# ============================================================
# ENTSO-E
# ============================================================

def get_local_delivery_day():
    """
    Return today's date in Greece.
    """

    now = datetime.now(TIMEZONE)

    return now.date()


def local_day_to_utc_strings(day):
    """
    Convert Greek local midnight -> UTC.

    This is important because Greece uses daylight saving time.
    """

    local_start = datetime(
        day.year,
        day.month,
        day.day,
        0,
        0,
        0,
        tzinfo=TIMEZONE,
    )

    local_end = local_start + timedelta(days=1)

    utc_start = local_start.astimezone(timezone.utc)
    utc_end = local_end.astimezone(timezone.utc)

    start_str = utc_start.strftime("%Y%m%d%H%M")
    end_str = utc_end.strftime("%Y%m%d%H%M")

    return start_str, end_str


def fetch_entsoe_prices(day):
    """
    Fetch Greek Day-Ahead prices for one delivery day.

    This function performs the actual ENTSO-E API request.
    """

    if not ENTSOE_API_KEY:
        raise RuntimeError(
            "ENTSOE_API_KEY was not found in the .env file."
        )

    period_start, period_end = local_day_to_utc_strings(day)

    params = {
        "securityToken": ENTSOE_API_KEY,
        "documentType": "A44",
        "in_Domain": GREECE_DOMAIN,
        "out_Domain": GREECE_DOMAIN,
        "periodStart": period_start,
        "periodEnd": period_end,
    }

    print()
    print("Requesting prices from ENTSO-E...")
    print(f"Delivery date: {day}")
    print(f"UTC period:    {period_start} -> {period_end}")

    response = requests.get(
        ENTSOE_URL,
        params=params,
        timeout=30,
    )

    response.raise_for_status()

    return parse_entsoe_response(response.text, day)


# ============================================================
# XML PARSER
# ============================================================

def parse_entsoe_response(xml_text, day):
    """
    Parse ENTSO-E A44 XML.

    Returns a list of quarter-hour price records.
    """

    import xml.etree.ElementTree as ET

    root = ET.fromstring(xml_text)

    namespace = {
        "ns": "urn:iec62325.351:tc57wg16:451-3:publicationdocument:7:3"
    }

    records = []

    for timeseries in root.findall(".//ns:TimeSeries", namespace):

        period = timeseries.find("ns:Period", namespace)

        if period is None:
            continue

        time_interval = period.find(
            "ns:timeInterval",
            namespace,
        )

        if time_interval is None:
            continue

        start_element = time_interval.find(
            "ns:start",
            namespace,
        )

        resolution_element = period.find(
            "ns:resolution",
            namespace,
        )

        if start_element is None or resolution_element is None:
            continue

        start_text = start_element.text
        resolution = resolution_element.text

        # We expect PT15M for the current 15-minute MTU.
        if resolution != "PT15M":
            print(
                f"Warning: received resolution {resolution}"
            )

        period_start = datetime.fromisoformat(
            start_text.replace("Z", "+00:00")
        )

        points = period.findall(
            "ns:Point",
            namespace,
        )

        for point in points:

            position_element = point.find(
                "ns:position",
                namespace,
            )

            price_element = point.find(
                "ns:price.amount",
                namespace,
            )

            if (
                position_element is None
                or price_element is None
            ):
                continue

            position = int(position_element.text)

            price_mwh = float(price_element.text)

            interval_start_utc = (
                period_start
                + timedelta(minutes=15 * (position - 1))
            )

            interval_start_local = (
                interval_start_utc.astimezone(TIMEZONE)
            )

            price_kwh = price_mwh / 1000.0

            records.append(
                {
                    "position": position,
                    "datetime": interval_start_local.isoformat(),
                    "price_mwh": price_mwh,
                    "price_kwh": price_kwh,
                }
            )

    records.sort(
        key=lambda x: x["datetime"]
    )

    return records


# ============================================================
# LOCAL CACHE
# ============================================================

def save_prices(day, records):
    """
    Save ENTSO-E data locally.

    After this point we can run unlimited tests without
    contacting ENTSO-E again.
    """

    data = {
        "delivery_date": str(day),
        "downloaded_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "source": "ENTSO-E",
        "bidding_zone": GREECE_DOMAIN,
        "resolution": "PT15M",
        "prices": records,
    }

    with CACHE_FILE.open(
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            data,
            file,
            indent=2,
            ensure_ascii=False,
        )

    print()
    print(f"Saved {len(records)} price records")
    print(f"Cache file: {CACHE_FILE}")


def load_prices():
    """
    Load prices from local cache.
    """

    if not CACHE_FILE.exists():
        return None

    with CACHE_FILE.open(
        "r",
        encoding="utf-8",
    ) as file:

        return json.load(file)


# ============================================================
# CACHE MANAGEMENT
# ============================================================

def get_prices(day, force_download=False):
    """
    Get prices.

    Normally:
        1. Try local cache.
        2. Only call ENTSO-E if cache is missing
           or force_download=True.
    """

    cached = load_prices()

    if not force_download and cached:

        if cached.get("delivery_date") == str(day):

            print()
            print("Using LOCAL ENTSO-E cache.")
            print(
                f"Cached records: "
                f"{len(cached.get('prices', []))}"
            )

            return cached["prices"]

    # Only here do we contact ENTSO-E.
    records = fetch_entsoe_prices(day)

    save_prices(day, records)

    return records


# ============================================================
# DISPLAY
# ============================================================

def display_prices(records):
    """
    Display the stored prices.
    """

    print()
    print("=" * 70)
    print("ENTSO-E GREECE DAY-AHEAD PRICES")
    print("=" * 70)

    for record in records:

        dt = datetime.fromisoformat(
            record["datetime"]
        )

        print(
            f"{dt.strftime('%Y-%m-%d %H:%M')}"
            f"   "
            f"{record['price_mwh']:8.2f} €/MWh"
            f"   "
            f"{record['price_kwh']:.5f} €/kWh"
        )

    print("=" * 70)


# ============================================================
# MAIN
# ============================================================

def main():

    print()
    print("ANJ Controller - Phase 1")
    print("ENTSO-E price acquisition only")
    print()

    today = get_local_delivery_day()

    print(f"Greek local date: {today}")
    print(f"Installation mode: {INSTALLATION_MODE}")

    # --------------------------------------------------------
    # IMPORTANT:
    #
    # force_download=False means:
    #
    #   if today's data already exists locally,
    #   NO ENTSO-E API CALL is made.
    #
    # Change to True only when you intentionally want
    # to download fresh data.
    # --------------------------------------------------------

    prices = get_prices(
        today,
        force_download=False,
    )

    display_prices(prices)


if __name__ == "__main__":
    main()