import os
import io
import requests
import pandas as pd
from datetime import datetime, timedelta
from config import TIMEZONE


ENEX_URL_TEMPLATE = (
    "https://www.enexgroup.gr/documents/20126/366820/"
    "{date_str}_EL-DAM_ResultsSummary_EN_v01.xlsx"
)


def fetch_enex_prices(day, file_path=None):
    """
    Fetch Greek Day-Ahead prices from EnExGroup Excel report.
    Can read from a local file path or download directly via URL.
    """
    if file_path and os.path.exists(file_path):
        print(f"[ENEX] Reading local Excel file: {file_path}")
        df = pd.read_excel(file_path, sheet_name=0)
    else:
        date_str = day.strftime("%Y%m%d")
        url = ENEX_URL_TEMPLATE.format(date_str=date_str)
        print(f"[ENEX] Downloading Day-Ahead prices from EnExGroup...")
        print(f"URL: {url}")

        response = requests.get(url, timeout=30)
        response.raise_for_status()
        df = pd.read_excel(io.BytesIO(response.content), sheet_name=0)

    return parse_enex_excel(df, day)


def parse_enex_excel(df, day):
    """
    Extract 96 quarter-hour MCP prices from the EnExGroup Excel structure.
    """
    # Find row containing 15min MCP (Greece Mainland 15min MCP)
    mcp_row = None
    for idx, row in df.iterrows():
        label = str(row.iloc[0]).strip()
        if "15min MCP" in label or "Greece Mainland" in label and "15min" in label:
            mcp_row = row
            break

    if mcp_row is None:
        raise ValueError("Could not find 'Greece Mainland (15min MCP)' row in EnExGroup Excel.")

    # Extract 96 values (columns 1 through 96)
    mcp_values = mcp_row.iloc[1:97].values

    if len(mcp_values) != 96:
        raise ValueError(f"Expected 96 price values from Excel, found {len(mcp_values)}")

    start_local = datetime(day.year, day.month, day.day, 0, 0, 0, tzinfo=TIMEZONE)
    records = []

    for i in range(96):
        current_dt = start_local + timedelta(minutes=15 * i)
        price_mwh = float(mcp_values[i])

        records.append({
            "position": i + 1,
            "datetime": current_dt.isoformat(),
            "price_mwh": price_mwh,
            "price_kwh": price_mwh / 1000.0,
        })

    return records