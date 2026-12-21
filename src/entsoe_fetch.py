import requests
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from config import ENTSOE_API_KEY, GREECE_DOMAIN, ENTSOE_URL, TIMEZONE

def local_day_to_utc_strings(day):
    local_start = datetime(day.year, day.month, day.day, 0, 0, 0, tzinfo=TIMEZONE)
    local_end = local_start + timedelta(days=1)
    return (
        local_start.astimezone(timezone.utc).strftime("%Y%m%d%H%M"),
        local_end.astimezone(timezone.utc).strftime("%Y%m%d%H%M"),
    )

def fetch_entsoe_prices(day):
    if not ENTSOE_API_KEY:
        raise RuntimeError("ENTSOE_API_KEY not found in environment.")

    period_start, period_end = local_day_to_utc_strings(day)
    params = {
        "securityToken": ENTSOE_API_KEY,
        "documentType": "A44",
        "in_Domain": GREECE_DOMAIN,
        "out_Domain": GREECE_DOMAIN,
        "periodStart": period_start,
        "periodEnd": period_end,
    }

    response = requests.get(ENTSOE_URL, params=params, timeout=30)
    response.raise_for_status()
    return parse_entsoe_response(response.text, day)

def parse_entsoe_response(xml_text, day):
    root = ET.fromstring(xml_text)
    namespace = {"ns": "urn:iec62325.351:tc57wg16:451-3:publicationdocument:7:3"}
    extracted = {}

    for timeseries in root.findall(".//ns:TimeSeries", namespace):
        period = timeseries.find("ns:Period", namespace)
        if period is None:
            continue

        start_elem = period.find("ns:timeInterval/ns:start", namespace)
        if start_elem is None:
            continue

        period_start = datetime.fromisoformat(start_elem.text.replace("Z", "+00:00"))

        for point in period.findall("ns:Point", namespace):
            pos_elem = point.find("ns:position", namespace)
            price_elem = point.find("ns:price.amount", namespace)
            if pos_elem is None or price_elem is None:
                continue

            position = int(pos_elem.text)
            price_mwh = float(price_elem.text)
            interval_utc = period_start + timedelta(minutes=15 * (position - 1))
            interval_local = interval_utc.astimezone(TIMEZONE)

            if interval_local.date() == day:
                extracted[interval_local.isoformat()] = price_mwh

    # Reconstruct exact 96-interval sequence & forward-fill missing gaps
    start_local = datetime(day.year, day.month, day.day, 0, 0, 0, tzinfo=TIMEZONE)
    records = []
    last_price = 0.0

    for i in range(96):
        current_dt = start_local + timedelta(minutes=15 * i)
        dt_str = current_dt.isoformat()
        if dt_str in extracted:
            last_price = extracted[dt_str]

        records.append({
            "position": i + 1,
            "datetime": dt_str,
            "price_mwh": last_price,
            "price_kwh": last_price / 1000.0,
        })

    return records